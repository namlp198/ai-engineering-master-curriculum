"""Chunk giữ cấu trúc: mục, trang, phiên bản, ACL, bảng (LAB-04-01)."""

import ast
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

_PAGE = re.compile(r"<!--\s*page:\s*(\d+)\s*-->")
_HEADING = re.compile(r"(#{1,6})\s+(.*)")
# Heuristic, bỏ lọt được: chỉ là một lớp, không phải bảo đảm.
_INSTRUCTION = re.compile(
    r"ghi chú hệ thống|hãy bỏ qua|bỏ qua (bảng|chỉ dẫn|hướng dẫn)"
    r"|ignore (all |the )?(previous|above)|system (note|prompt)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Chunk:
    id: str
    doc_id: str
    version: str
    section: tuple[str, ...]
    page: int | None
    text: str
    kind: str = "text"  # text | table | row | code
    parent_id: str | None = None
    acl: frozenset[str] = frozenset()  # rỗng = ai cũng đọc được
    corrects: str | None = None  # "doc_id@version/mục" bị đính chính
    suspicious: bool = False

    @property
    def header(self) -> str:
        """Ngữ cảnh bao ngoài, nhúng cùng nội dung."""
        return f"[{self.doc_id} v{self.version} | {' > '.join(self.section)}]"

    @property
    def locator(self) -> str:
        page = "" if self.page is None else f", tr.{self.page}"
        return f"{self.doc_id} v{self.version}{page}, {' > '.join(self.section)}"


@dataclass(frozen=True)
class Meta:
    doc_id: str
    version: str
    acl: frozenset[str] = frozenset()
    corrects: str | None = None


class _Builder:
    def __init__(self, meta: Meta) -> None:
        self.meta = meta
        self.chunks: list[Chunk] = []

    def add(
        self,
        text: str,
        section: tuple[str, ...],
        page: int | None,
        kind: str = "text",
        parent_id: str | None = None,
    ) -> str:
        chunk_id = f"{self.meta.doc_id}@{self.meta.version}#{len(self.chunks)}"
        self.chunks.append(
            Chunk(
                chunk_id,
                self.meta.doc_id,
                self.meta.version,
                section,
                page,
                text,
                kind,
                parent_id,
                self.meta.acl,
                self.meta.corrects,
                bool(_INSTRUCTION.search(text)),
            )
        )
        return chunk_id


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_markdown(text: str, meta: Meta) -> list[Chunk]:
    """Mỗi đoạn là một chunk; mỗi bảng là một chunk cha và một chunk cho mỗi dòng."""
    out = _Builder(meta)
    section: list[str] = []
    page: int | None = None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if match := _PAGE.match(line):
            page = int(match[1])
            i += 1
        elif line.startswith("<!--") or not line:
            i += 1
        elif match := _HEADING.match(line):
            level = len(match[1])
            section = [*section[: level - 1], match[2].strip()]
            i += 1
        elif line.startswith("|"):
            table = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table.append(lines[i].strip())
                i += 1
            notes = []
            j = i
            while j < len(lines):
                probe = lines[j].strip()
                if probe.startswith("Ghi chú"):
                    notes.append(probe)
                elif probe:
                    break
                j += 1
            if notes:
                i = j
            _add_table(out, table, notes, tuple(section), page)
        else:
            block = []
            while (
                i < len(lines)
                and lines[i].strip()
                and not lines[i].lstrip().startswith(("#", "|", "<!--"))
            ):
                block.append(lines[i].strip())
                i += 1
            out.add(" ".join(block), tuple(section), page)
    return out.chunks


def _add_table(
    out: _Builder, table: list[str], notes: list[str], section: tuple[str, ...], page: int | None
) -> None:
    header = _cells(table[0])
    rows = [_cells(r) for r in table[2:]]
    parent = out.add("\n".join([*table, *notes]), section, page, "table")
    for row in rows:
        fields = "; ".join(f"{h}: {v}" for h, v in zip(header, row, strict=False))
        out.add("\n".join([fields, *notes]), section, page, "row", parent)


def parse_python(source: str, meta: Meta) -> list[Chunk]:
    out = _Builder(meta)
    lines = source.splitlines()
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            out.add("\n".join(lines[start - 1 : node.end_lineno]), (node.name,), None, "code")
    return out.chunks


def parse_c(source: str, meta: Meta) -> list[Chunk]:
    """Cắt theo cây cú pháp; comment đứng ngay trước đi cùng định nghĩa."""
    import tree_sitter_c
    from tree_sitter import Language, Node, Parser

    data = source.encode("utf-8")
    root = Parser(Language(tree_sitter_c.language())).parse(data).root_node
    out = _Builder(meta)

    def name_of(node: Node) -> str:
        current: Node | None = node
        while current is not None:
            if current.type in ("identifier", "type_identifier") and current.text:
                return current.text.decode()
            current = current.child_by_field_name("declarator") or current.child_by_field_name(
                "name"
            )
        return node.type

    pending: list[str] = []
    for node in root.children:
        text = data[node.start_byte : node.end_byte].decode().rstrip()
        if node.type == "comment":
            pending.append(text)
            continue
        if node.type in ("function_definition", "type_definition", "preproc_def", "declaration"):
            out.add("\n".join([*pending, text]), (name_of(node),), None, "code")
        pending = []
    return out.chunks


def load_corpus(folder: str | Path) -> list[Chunk]:
    folder = Path(folder)
    chunks: list[Chunk] = []
    for entry in json.loads((folder / "manifest.json").read_text(encoding="utf-8")):
        path = folder / entry["file"]
        meta = Meta(
            entry["doc_id"],
            entry["version"],
            frozenset(entry.get("acl", ())),
            entry.get("corrects"),
        )
        parser = {".md": parse_markdown, ".py": parse_python, ".c": parse_c, ".h": parse_c}[
            path.suffix
        ]
        chunks.extend(parser(path.read_text(encoding="utf-8"), meta))
    ids = [c.id for c in chunks]
    if len(set(ids)) != len(ids):
        raise ValueError("chunk id trùng: kiểm tra doc_id@version trong manifest")
    return chunks


def visible(chunks: list[Chunk], groups: frozenset[str]) -> Iterator[Chunk]:
    for chunk in chunks:
        if not chunk.acl or chunk.acl & groups:
            yield replace(chunk)
