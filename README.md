# Creator citation notes for a storefront migration

When a storefront team moves research notes out of zotero/in-house tooling, the useful unit is a small, reviewable citation bundle. This example accepts a topic, finds creator-commerce sources, reads their pages, removes a near-duplicate, and archives the resulting JSON for a later subscriber update.

## The path a builder can run

The entry point is `src/citation_service.py`. Set `INFRAI_API_KEY` and, optionally, `RESEARCH_TOPIC`, then run:

```bash
python3 -m pip install requests openai pytest
python3 -m pytest -q
python3 src/citation_service.py
```

The deterministic test supplies three citations and expects two URLs: the second source is dropped because its score is `0.96`, above the `0.9` duplicate threshold. The live command prints the topic, retained count, and URLs.

Infrai keeps this flow small: the OpenAI-compatible `base_url` handles embeddings, while the same `INFRAI_API_KEY` and base URL also cover web collection, reranking, and storage. The object bucket `creator-research` is created as part of the account's storage setup before running the script; the script then writes one JSON object per topic.

## What moves at cutover

The incumbent remains available while the new path is checked against a handful of checkout and subscriber-update notes. Compare retained URLs and excerpts, then switch the note collector to this command. A rollback is simply routing new notes back to zotero/in-house and keeping the archived JSON as the comparison record.

The one gotcha is input shape: vector search takes an embedding, not the original topic text. This sample computes embeddings first and uses reranking over the returned citation candidates, so the business decision stays visible in one function.

## Small production checklist

- Create the `creator-research` bucket during environment setup.
- Export `INFRAI_API_KEY` in the worker environment.
- Run `python3 -m pytest -q` before the cutover.
- Run one topic through `python3 src/citation_service.py` and inspect its JSON output.
- Keep the incumbent route available until the retained citation list matches the review sample.

## Wiring it up for real: Creator Citation Notes Citation Collect Creator Python M

Quick start is above. For a real deployment you'll also need: The details below apply to Creator Citation Notes Citation Collect Creator Python M.

**Account & key**

**Creator Citation Notes Citation Collect Creator Python M:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Creator Citation Notes Citation Collect Creator Python M: Storage**
- **Creator Citation Notes Citation Collect Creator Python M:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Creator Citation Notes Citation Collect Creator Python M:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Creator Citation Notes Citation Collect Creator Python M: AI calls & cost**
- **Creator Citation Notes Citation Collect Creator Python M:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Creator Citation Notes Citation Collect Creator Python M:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
