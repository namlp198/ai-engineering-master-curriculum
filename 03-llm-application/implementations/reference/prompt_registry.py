"""Prompt Registry: mỗi phiên bản là một file, không sửa sau khi đã khóa (LAB-03-02).

<root>/<tên>/v<N>.md      nội dung
<root>/lock.json          {"<tên>/v<N>": "<hash>"}

python prompt_registry.py <root> --lock     # khóa các phiên bản mới
python prompt_registry.py <root>            # kiểm tra, thoát 1 nếu lệch
"""

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


class PromptError(Exception):
    pass


@dataclass(frozen=True)
class Prompt:
    name: str
    version: int
    digest: str
    text: str

    @property
    def id(self) -> str:
        return f"{self.name}@v{self.version}+{self.digest}"


def digest(text: str) -> str:
    # Chuẩn hóa xuống dòng để Windows và CI Linux ra cùng một hash.
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]


class Registry:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def _versions(self, name: str) -> dict[int, Path]:
        found = {}
        for path in (self.root / name).glob("v*.md"):
            match = re.fullmatch(r"v(\d+)", path.stem)
            if match:
                found[int(match[1])] = path
        return found

    def get(self, name: str, version: int | None = None) -> Prompt:
        versions = self._versions(name)
        if version is None and versions:
            version = max(versions)
        if version not in versions:
            raise PromptError(f"không có prompt {name} phiên bản {version}")
        text = versions[version].read_text(encoding="utf-8")
        return Prompt(name, version, digest(text), text)

    def current(self) -> dict[str, str]:
        out = {}
        for folder in sorted(p for p in self.root.iterdir() if p.is_dir()):
            for version in sorted(self._versions(folder.name)):
                out[f"{folder.name}/v{version}"] = self.get(folder.name, version).digest
        return out

    def _locked(self) -> dict[str, str]:
        path = self.root / "lock.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def verify(self) -> list[str]:
        locked, current = self._locked(), self.current()
        problems = [f"{k}: đã khóa nhưng bị xóa" for k in locked if k not in current]
        for key, value in current.items():
            if key not in locked:
                problems.append(f"{key}: chưa khóa")
            elif locked[key] != value:
                problems.append(f"{key}: nội dung đổi sau khi khóa, hãy tạo phiên bản mới")
        return problems

    def lock(self) -> None:
        """Chỉ thêm phiên bản mới; không bao giờ ghi đè hash cũ."""
        merged = {**self.current(), **self._locked()}
        (self.root / "lock.json").write_text(
            json.dumps(merged, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
        )


def as_data(tag: str, text: str) -> str:
    """Bọc dữ liệu không tin cậy; escape để nội dung không tự đóng thẻ."""
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"<{tag}>\n{safe}\n</{tag}>"


def main() -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra hoặc khóa prompt")
    parser.add_argument("root")
    parser.add_argument("--lock", action="store_true")
    args = parser.parse_args()
    registry = Registry(args.root)
    if args.lock:
        registry.lock()
    problems = registry.verify()
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
