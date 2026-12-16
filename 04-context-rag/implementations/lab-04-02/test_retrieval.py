import json
from pathlib import Path

import httpx
import pytest
from documents import Meta, load_corpus, parse_markdown
from retrieval import (
    BM25,
    CONFIGS,
    HashingEmbedder,
    HttpEmbedder,
    Retriever,
    identifiers,
    rrf,
    tokenize,
)

CORPUS = Path(__file__).resolve().parents[1] / "corpus"


class Recorder:
    """Reranker giả: ghi lại mọi đoạn nó được thấy."""

    def __init__(self):
        self.seen = []

    def score(self, query, texts):
        self.seen.extend(texts)
        return [float("9 mA" in t) for t in texts]


@pytest.fixture(scope="module")
def chunks():
    pytest.importorskip("tree_sitter_c")
    return load_corpus(CORPUS)


def test_tokenize_keeps_identifiers():
    assert tokenize("USART_CR1 0x40023830") == ["usart_cr1", "usart", "cr1", "0x40023830"]
    assert identifiers("Bit OVER8 của USART_CR1 tại 0x40011000 và uart_enable()") == {
        "over8",
        "usart_cr1",
        "0x40011000",
        "uart_enable",
    }


def test_bm25_prefers_rare_exact_term():
    docs = [tokenize(t) for t in ["clock usart", "clock gpio", "clock rcc_apb2enr"]]
    bm25 = BM25(docs)
    assert max(range(3), key=lambda i: bm25.score(tokenize("clock RCC_APB2ENR"), i)) == 2


def test_rrf_rewards_agreement():
    assert rrf([["a", "b", "c"], ["b", "c", "a"]])[0] == "b"


@pytest.mark.parametrize("config", ["bm25", "hybrid"])
def test_exact_hex_address(chunks, config):
    hit = Retriever(chunks, HashingEmbedder(), config).search("0x40023844", k=1)[0]
    assert "RCC_APB2ENR" in hit.section


def test_version_in_question_filters_other_versions(chunks):
    retriever = Retriever(chunks, HashingEmbedder())
    hits = retriever.search("Dòng ra mỗi chân I/O theo datasheet v1.0?", k=10)
    assert {c.version for c in hits if c.doc_id == "wb32-ds"} == {"1.0"}
    compare = retriever.search("So dòng ra mỗi chân giữa v1.0 và v2.1", k=10)
    assert {c.version for c in compare if c.doc_id == "wb32-ds"} == {"1.0", "2.1"}
    both = retriever.search("Dòng ra mỗi chân I/O?", k=10)
    assert {c.version for c in both if c.doc_id == "wb32-ds"} == {"1.0", "2.1"}


@pytest.mark.parametrize("config", CONFIGS)
def test_acl_applies_before_ranking_and_rerank(chunks, config):
    reranker = Recorder()
    retriever = Retriever(chunks, HashingEmbedder(), config, reranker)
    query = "ZX-900 chân PA9 rev B dòng tối đa"
    outsider = retriever.search(query, k=50)
    assert all(c.doc_id != "wb32-internal" for c in outsider)
    assert not any("ZX-900" in t for t in reranker.seen)
    insider = retriever.search(query, k=5, groups=frozenset({"hw-team"}))
    assert any(c.doc_id == "wb32-internal" for c in insider)


def test_expand_respects_acl(chunks):
    retriever = Retriever(chunks, HashingEmbedder())
    secret = [c for c in chunks if c.doc_id == "wb32-internal"]
    assert retriever.expand(secret) == []


def test_row_hit_expands_to_table_and_errata(chunks):
    retriever = Retriever(chunks, HashingEmbedder())
    row = next(c for c in chunks if c.version == "2.1" and c.kind == "row" and "OVER8" in c.text)
    expanded = retriever.expand([row])
    assert expanded[0].id == row.parent_id
    assert any(c.doc_id == "wb32-errata" for c in expanded)
    assert retriever.expand([row], max_chars=10) == []


def test_contextual_headers_add_section_to_search():
    md = "# Bo mạch\n## Nguồn cấp\nTối đa 3.6 V.\n## Truyền thông\nTối đa 1 Mbit.\n"
    chunks = parse_markdown(md, Meta("d", "1"))
    with_header = Retriever(chunks, HashingEmbedder(), "bm25")
    assert with_header.search("nguồn cấp", k=1)[0].text == "Tối đa 3.6 V."
    without = Retriever(chunks, HashingEmbedder(), "bm25", contextual_headers=False)
    assert without.search("nguồn cấp", k=1) == []


def test_http_embedder_orders_by_index():
    def handler(request):
        assert json.loads(request.content) == {"model": "m", "input": ["a", "b"]}
        data = [{"index": 1, "embedding": [0, 1]}, {"index": 0, "embedding": [1, 0]}]
        return httpx.Response(200, json={"data": data})

    embedder = HttpEmbedder("m", transport=httpx.MockTransport(handler))
    assert embedder.embed(["a", "b"]).tolist() == [[1, 0], [0, 1]]


def test_config_validation(chunks):
    with pytest.raises(ValueError):
        Retriever(chunks, HashingEmbedder(), "hybrid_rerank")
    with pytest.raises(ValueError):
        Retriever(chunks, HashingEmbedder(), "magic")
