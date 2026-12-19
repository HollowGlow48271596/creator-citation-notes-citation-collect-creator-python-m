"""Collect, deduplicate, and archive creator-commerce research citations."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from dataclasses import dataclass
from typing import Any

class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiHttp:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc"):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        import requests

        for attempt in range(4):
            response = requests.request("POST", self.base_url + path, headers=self.headers, json=body, timeout=30)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if response.status_code == 429 and attempt < 3:
                    delay = float(response.headers.get("Retry-After", 2**attempt))
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "request_rejected"), error, response.status_code)
            if response.status_code >= 500:
                raise InfraiError("server_response", envelope, response.status_code)
            return envelope["data"]
        raise InfraiError("retry_exhausted", {}, 429)

    def put(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        import requests

        response = requests.request("PUT", self.base_url + path, headers=self.headers, json=body, timeout=30)
        envelope = response.json()
        if not envelope.get("ok"):
            error = envelope.get("error", {})
            raise InfraiError(error.get("code", "request_rejected"), error, response.status_code)
        return envelope["data"]


@dataclass(frozen=True)
class ResearchRequest:
    topic: str
    max_results: int = 6


@dataclass(frozen=True)
class Citation:
    title: str
    url: str
    excerpt: str


def unique_citations(citations: list[Citation], similarity: list[float], threshold: float = 0.9) -> list[Citation]:
    """Keep the first citation in each near-duplicate group."""
    chosen: list[Citation] = []
    for citation, score in zip(citations, similarity):
        if score < threshold or not chosen:
            chosen.append(citation)
    return chosen


def collect(request: ResearchRequest, client: InfraiHttp, openai_client: OpenAI) -> list[Citation]:
    found = client.post("/v1/web/search", {"query": request.topic, "max_results": request.max_results, "include_domains": [], "exclude_domains": []})
    citations = [Citation(item["title"], item["url"], item.get("snippet", "")) for item in found["results"]]
    scraped = [client.post("/v1/web/scrape", {"url": item.url, "format": "markdown"}) for item in citations]
    vectors = openai_client.embeddings.create(model="text-embedding-3-small", input=[item.excerpt for item in citations]).data
    candidates = [{"id": str(index), "text": item.excerpt} for index, item in enumerate(citations)]
    ranked = client.post("/v1/ai/rerank", {"query": request.topic, "candidates": candidates, "top_k": len(candidates), "model": "auto", "vendor": "qwen"})
    scores_by_id = {
        str(item["id"]): float(item.get("relevance_score", 0))
        for item in ranked["results"]
    }
    scores = [scores_by_id.get(str(index), 0.0) for index in range(len(citations))]
    selected = unique_citations(citations, scores)
    archive = json.dumps({"topic": request.topic, "citations": [item.__dict__ for item in selected], "pages": scraped}).encode()
    key = hashlib.sha256(request.topic.encode()).hexdigest() + ".json"
    body = {"data_base64": base64.b64encode(archive).decode(), "content_type": "application/json", "idempotency_key": key}
    client.put(f"/v1/storage/object/put/creator-research/{key}", body)
    return selected


def main() -> None:
    from openai import OpenAI

    key = os.environ["INFRAI_API_KEY"]
    request = ResearchRequest(os.environ.get("RESEARCH_TOPIC", "creator checkout and subscriber updates"))
    client = InfraiHttp(key)
    openai_client = OpenAI(api_key=key, base_url="https://api.infrai.cc/v1")
    citations = collect(request, client, openai_client)
    print(json.dumps({"topic": request.topic, "citation_count": len(citations), "urls": [item.url for item in citations]}))


if __name__ == "__main__":
    main()
