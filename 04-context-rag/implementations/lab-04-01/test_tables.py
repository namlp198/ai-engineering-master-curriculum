import pytest
from tables import Fragment, extract_pdf, merge

HEADER = ["Offset", "Register", "Reset", "Unit"]


def test_header_and_footnote_reach_the_last_page():
    (table,) = merge(
        [
            Fragment(1, [HEADER, ["0x00", "CR1", "0", "-"]], ["(1) measured at 25 C"]),
            Fragment(2, [HEADER, ["0x04", "CR2", "0", "-"]]),
            Fragment(3, [["0x08", "BRR", "0", "MHz"]]),
        ]
    )
    page, record = table.records()[-1]
    assert page == 3
    assert record == "Offset: 0x08; Register: BRR; Reset: 0; Unit: MHz\n(1) measured at 25 C"
    assert len(table.rows) == 3


@pytest.mark.parametrize(
    "second",
    [
        Fragment(3, [["a", "b", "c", "d"]]),  # không liền trang
        Fragment(2, [["a", "b"]]),  # khác số cột
        Fragment(2, [["a", "b", "c", "d"]], starts_page=False),  # có chữ xen giữa
    ],
)
def test_unrelated_tables_are_not_merged(second):
    assert len(merge([Fragment(1, [HEADER, ["1", "2", "3", "4"]]), second])) == 2


def test_real_three_page_pdf(tmp_path):
    pytest.importorskip("pdfplumber")
    pytest.importorskip("reportlab")
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate

    path = tmp_path / "regs.pdf"
    rows = [HEADER] + [[f"0x{i * 4:03X}", f"REG{i}", "0", "MHz"] for i in range(100)]
    grid = [("GRID", (0, 0), (-1, -1), 0.5, "black")]
    SimpleDocTemplate(str(path), pagesize=A4).build(
        [
            LongTable(rows, repeatRows=0, style=grid),
            Paragraph("(1) Values at 25 C", getSampleStyleSheet()["Normal"]),
        ]
    )
    fragments = extract_pdf(path)
    assert len({f.page for f in fragments}) == 3
    (table,) = merge(fragments)
    assert table.header == HEADER and len(table.rows) == 100
    page, record = table.records()[-1]
    assert page == 3
    assert "Register: REG99" in record and "Unit: MHz" in record and "25 C" in record
