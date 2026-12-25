"""Bounded, read-only access to a unified pull request diff."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

MAX_DIFF_BYTES = 400_000
MAX_FILE_LINES = 1_500
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


@dataclass
class ChangedFile:
    path: str
    lines: list[str] = field(default_factory=list)
    added_lines: set[int] = field(default_factory=set)


class PatchStore:
    """Indexes a git-style diff without accessing a checkout or running code."""

    def __init__(self, diff: str):
        if len(diff.encode("utf-8")) > MAX_DIFF_BYTES:
            raise ValueError(f"Diff exceeds {MAX_DIFF_BYTES} bytes; split the PR first")
        self.files: dict[str, ChangedFile] = {}
        self._parse(diff)
        if not self.files:
            raise ValueError("No changed files found in the unified diff")

    def _parse(self, diff: str) -> None:
        current: ChangedFile | None = None
        old_line = new_line = 0
        in_hunk = False
        for raw in diff.splitlines():
            if raw.startswith("diff --git "):
                current = None
                in_hunk = False
                continue
            if raw.startswith("+++ b/"):
                path = raw[6:]
                if path and path not in self.files:
                    current = ChangedFile(path)
                    self.files[path] = current
                else:
                    current = self.files.get(path)
                in_hunk = False
                continue
            if raw.startswith("+++ /dev/null"):
                current = None
                in_hunk = False
                continue
            if current is None:
                continue
            match = HUNK.match(raw)
            if match:
                old_line, new_line = map(int, match.groups())
                current.lines.append(raw)
                in_hunk = True
                continue
            if not in_hunk:
                continue
            if raw.startswith("+"):
                current.added_lines.add(new_line)
                current.lines.append(f"new:{new_line} {raw}")
                new_line += 1
            elif raw.startswith("-"):
                current.lines.append(f"old:{old_line} {raw}")
                old_line += 1
            elif raw.startswith(" "):
                current.lines.append(f"new:{new_line} {raw}")
                old_line += 1
                new_line += 1
            elif raw.startswith("\\"):
                current.lines.append(raw)

    def list_changed_files(self) -> str:
        return json.dumps({"files": [
            {"path": f.path, "added_lines": len(f.added_lines), "patch_lines": len(f.lines)}
            for f in self.files.values()
        ]})

    def read_patch(self, path: str, start: int = 0) -> str:
        if path not in self.files:
            return json.dumps({"error": "Unknown changed file"})
        if not isinstance(start, int) or start < 0:
            return json.dumps({"error": "start must be a nonnegative integer"})
        f = self.files[path]
        end = min(start + 120, len(f.lines), MAX_FILE_LINES)
        return json.dumps({
            "path": path,
            "start": start,
            "next_start": end if end < min(len(f.lines), MAX_FILE_LINES) else None,
            "truncated_file": len(f.lines) > MAX_FILE_LINES,
            "patch": "\n".join(f.lines[start:end]),
        })

    def is_added_line(self, path: str, line: int) -> bool:
        return path in self.files and line in self.files[path].added_lines
