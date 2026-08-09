from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {
    ".bat",
    ".command",
    ".css",
    ".html",
    ".js",
    ".json",
    ".md",
    ".py",
    ".sh",
    ".txt",
    ".yaml",
    ".yml",
}
TEXT_FILENAMES = {"LICENSE", ".editorconfig", ".gitignore"}

PRIVATE_PATH_PATTERNS = (
    re.compile("/" + "Users" + r"/[^/\s]+/"),
    re.compile("/" + "home" + r"/[^/\s]+/"),
    re.compile(r"[A-Za-z]:\\Users\\[^\\\s]+\\", re.IGNORECASE),
)
SECRET_PATTERNS = (
    re.compile(r"gh[opstu]_[A-Za-z0-9_]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def tracked_text_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
    )
    paths = []
    for item in result.stdout.decode("utf-8").split("\0"):
        if not item:
            continue
        path = REPOSITORY_ROOT / item
        if path.name in TEXT_FILENAMES or path.suffix.lower() in TEXT_SUFFIXES:
            paths.append(path)
    return paths


class RepositoryHygieneTestCase(unittest.TestCase):
    def test_tracked_files_do_not_contain_private_paths_or_secrets(self) -> None:
        findings: list[str] = []
        for path in tracked_text_files():
            content = path.read_text(encoding="utf-8")
            for line_number, line in enumerate(content.splitlines(), start=1):
                if any(pattern.search(line) for pattern in PRIVATE_PATH_PATTERNS):
                    findings.append(f"{path.relative_to(REPOSITORY_ROOT)}:{line_number}: private path")
                if any(pattern.search(line) for pattern in SECRET_PATTERNS):
                    findings.append(f"{path.relative_to(REPOSITORY_ROOT)}:{line_number}: possible secret")

        self.assertEqual([], findings, "\n".join(findings))


if __name__ == "__main__":
    unittest.main()
