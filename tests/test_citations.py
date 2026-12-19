from src.citation_service import Citation, unique_citations


def test_near_duplicate_research_sources_keep_one_source():
    citations = [
        Citation("Checkout notes", "https://one.example", "same checkout guidance"),
        Citation("Checkout notes mirror", "https://two.example", "same checkout guidance"),
        Citation("Subscriber updates", "https://three.example", "different update guidance"),
    ]

    result = unique_citations(citations, [0.2, 0.96, 0.3])

    assert [item.url for item in result] == ["https://one.example", "https://three.example"]
