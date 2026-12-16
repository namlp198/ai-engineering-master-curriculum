"""Ghép bảng trải nhiều trang PDF (LAB-04-01)."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

_NOTE = re.compile(r"^(\(\d+\)|Note|Ghi chú)")


@dataclass
class Fragment:
    page: int
    rows: list[list[str]]  # gồm cả dòng tiêu đề nếu trang đó lặp lại
    footnotes: list[str] = field(default_factory=list)
    starts_page: bool = True  # bảng nằm đầu trang
    ends_page: bool = True  # không có chữ thường nào sau bảng


@dataclass
class Table:
    header: list[str]
    rows: list[tuple[int, list[str]]]  # (trang, ô)
    footnotes: list[str]

    def records(self) -> list[tuple[int, str]]:
        """Mỗi dòng tự đủ nghĩa: tên cột, giá trị, và mọi footnote."""
        out = []
        for page, row in self.rows:
            fields = "; ".join(f"{h}: {v}" for h, v in zip(self.header, row, strict=True))
            out.append((page, "\n".join([fields, *self.footnotes])))
        return out


def merge(fragments: Sequence[Fragment]) -> list[Table]:
    """Nối mảnh vào bảng trước khi: trang liền kề, cùng số cột, và không có chữ xen giữa."""
    tables: list[Table] = []
    previous: Fragment | None = None
    for fragment in fragments:
        rows = [r for r in fragment.rows if any(cell for cell in r)]
        if not rows:
            continue
        continued = (
            previous is not None
            and previous.ends_page
            and fragment.starts_page
            and fragment.page == previous.page + 1
            and len(rows[0]) == len(tables[-1].header)
        )
        if continued:
            table = tables[-1]
            if rows[0] == table.header:
                rows = rows[1:]
        else:
            table = Table(rows[0], [], [])
            tables.append(table)
            rows = rows[1:]
        table.rows.extend((fragment.page, r) for r in rows)
        table.footnotes.extend(n for n in fragment.footnotes if n not in table.footnotes)
        previous = fragment
    return tables


def extract_pdf(path: str | Path) -> list[Fragment]:
    """Cho PDF có chữ và bảng kẻ viền. PDF scan hoặc bảng không viền cần công cụ khác."""
    import pdfplumber

    fragments: list[Fragment] = []
    with pdfplumber.open(path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            found = page.find_tables()
            lines = page.extract_text_lines()
            outside = [
                line
                for line in lines
                if not any(t.bbox[1] <= line["top"] <= t.bbox[3] for t in found)
            ]
            notes = [line["text"] for line in outside if _NOTE.match(line["text"])]
            prose = [line for line in outside if not _NOTE.match(line["text"])]
            for table in found:
                rows = [[(c or "").replace("\n", " ").strip() for c in r] for r in table.extract()]
                top, bottom = table.bbox[1], table.bbox[3]
                fragments.append(
                    Fragment(
                        number,
                        rows,
                        notes,
                        starts_page=not any(line["top"] < top for line in prose),
                        ends_page=not any(line["top"] > bottom for line in prose),
                    )
                )
    return fragments
