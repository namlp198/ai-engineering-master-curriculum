from pathlib import Path

import pytest
from documents import Meta, load_corpus, parse_c, parse_markdown, parse_python

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
META = Meta("d", "1.0")


def test_table_rows_keep_header_footnote_and_parent():
    md = (
        "<!-- page: 7 -->\n# A\n## B\n"
        "| Tên | Max | Đơn vị |\n|---|---|---|\n| VDD | 3.6 | V |\n\n"
        "Ghi chú (1): ở 25 °C.\n"
    )
    table, row = parse_markdown(md, META)
    assert (table.kind, row.kind, row.parent_id) == ("table", "row", table.id)
    assert row.text == "Tên: VDD; Max: 3.6; Đơn vị: V\nGhi chú (1): ở 25 °C."
    assert row.section == ("A", "B") and row.page == 7
    assert row.header == "[d v1.0 | A > B]"


def test_heading_levels_reset_the_path():
    chunks = parse_markdown("# A\n## B\nx\n## C\ny\n# D\nz\n", META)
    assert [c.section for c in chunks] == [("A", "B"), ("A", "C"), ("D",)]


def test_python_splits_by_definition():
    source = "import os\n\n@dec\ndef f():\n    return 1\n\nclass G:\n    pass\n"
    chunks = parse_python(source, META)
    assert [c.section for c in chunks] == [("f",), ("G",)]
    assert chunks[0].text.startswith("@dec")


def test_c_splits_by_syntax_and_keeps_comment():
    pytest.importorskip("tree_sitter_c")
    chunks = parse_c((CORPUS / "uart.c").read_text(encoding="utf-8"), META)
    by_name = {c.section[0]: c for c in chunks}
    assert {"USART_CR1_UE", "usart_t", "uart_enable", "uart_disable"} <= set(by_name)
    assert by_name["uart_enable"].suspicious and not by_name["uart_disable"].suspicious
    assert by_name["uart_disable"].text.endswith("}")


def test_corpus_metadata():
    pytest.importorskip("tree_sitter_c")
    chunks = load_corpus(CORPUS)
    assert len({c.id for c in chunks}) == len(chunks)
    assert {c.acl for c in chunks if c.doc_id == "wb32-internal"} == {frozenset({"hw-team"})}
    assert all(c.corrects for c in chunks if c.doc_id == "wb32-errata")
