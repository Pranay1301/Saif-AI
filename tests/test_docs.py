import re
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path(__file__).resolve().parents[1]
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HTML_LINK = re.compile(r"(?:href|src)=['\"]([^'\"]+)['\"]")


def local_targets(document: Path) -> list[Path]:
    text = document.read_text(encoding="utf-8")
    targets = MARKDOWN_LINK.findall(text) + HTML_LINK.findall(text)
    resolved = []
    for target in targets:
        target = target.strip().split(maxsplit=1)[0]
        parsed = urlparse(target)
        if parsed.scheme or target.startswith(("#", "//")):
            continue
        relative = unquote(parsed.path)
        if relative:
            resolved.append((document.parent / relative).resolve())
    return resolved


def test_local_documentation_links_resolve() -> None:
    documents = [ROOT / "README.md", ROOT / "SUBMISSION.md", *sorted((ROOT / "docs").glob("*.md"))]
    broken = [
        (document.relative_to(ROOT), target)
        for document in documents
        for target in local_targets(document)
        if not target.exists()
    ]
    assert not broken
