"""Sinh README cho từng module từ CURRICULUM.md (nguồn chuẩn).

Dùng: python tools/build_repo.py .
Chỉ ghi đè README.md của module; bài học và lab viết tay không bị đụng tới.
"""

import io
import re
import sys
from pathlib import Path

FOLDERS = {
    "M00": "00-engineering-prerequisites",
    "M01": "01-ml-fundamentals",
    "M02": "02-llm-fundamentals",
    "M03": "03-llm-application",
    "M04": "04-context-rag",
    "M05": "05-tools-integration",
    "M06": "06-agent-engineering",
    "M07": "07-evaluation",
    "M08": "08-security-governance",
    "M09": "09-production-edge",
    "M10": "10-ai-assisted-engineering",
    "M11": "11-capstone",
}
MARKER = "<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->"


def modules(text: str) -> dict[str, str]:
    """Trả về {mã module: nội dung} cho mọi mục '# Mxx — ...'."""
    found: dict[str, str] = {}
    code, buffer, fenced = None, [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        heading = None if fenced else re.match(r"# (M\d\d)?", line)
        if heading and line.startswith("# "):
            if code:
                found[code] = "\n".join(buffer)
            code, buffer = heading.group(1), []
        if code:
            buffer.append(line)
    if code:
        found[code] = "\n".join(buffer)
    return {key: re.sub(r"\n---\s*$", "", value.rstrip()) + "\n" for key, value in found.items()}


def main(root: Path) -> None:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định là cp1252
    found = modules((root / "CURRICULUM.md").read_text(encoding="utf-8"))
    missing = sorted(set(FOLDERS) - set(found))
    if missing:
        sys.exit(f"CURRICULUM.md thiếu module: {', '.join(missing)}")
    for code, folder in FOLDERS.items():
        target = root / folder
        target.mkdir(exist_ok=True)
        links = [
            f"- [{path.stem}]({kind}/{path.name})"
            for kind in ("lessons", "labs")
            for path in sorted((target / kind).glob("*.md"))
        ]
        index = "\n## Bài học và lab trong repo\n\n" + "\n".join(links) + "\n" if links else ""
        (target / "README.md").write_text(
            f"{MARKER}\n\n{found[code]}{index}", encoding="utf-8", newline="\n"
        )
    print(f"Đã sinh {len(FOLDERS)} README module")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
