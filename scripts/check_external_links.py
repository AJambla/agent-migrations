"""Check external links in the documentation.

Only definitively dead links (HTTP 404/410) fail the check. Transient or
bot-blocking responses (timeouts, 403, 429, 5xx) are reported as warnings so
the scheduled workflow does not flap on other people's rate limits.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

URL_RE = re.compile(r"https?://[^\s<>\"')\]]+")
TRAILING = ".,;:!?`"
SKIP_HOSTS = {"localhost", "127.0.0.1", "example.com", "example.org", "example.net"}
SEARCH_PATHS = (
    "README.md",
    "CONTRIBUTING.md",
    "AGENTS.md",
    "CHANGELOG.md",
    "KNOWN_LIMITATIONS.md",
    "docs",
    "skills",
    "Project-docs",
)


def extract_urls(text: str) -> list[str]:
    urls = []
    for match in URL_RE.findall(text):
        url = match.rstrip(TRAILING)
        host = urlparse(url).hostname or ""
        if host in SKIP_HOSTS or host.endswith(".example.com"):
            continue
        if url not in urls:
            urls.append(url)
    return urls


def collect_urls(root: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for entry in SEARCH_PATHS:
        path = root / entry
        files = [path] if path.is_file() else sorted(path.rglob("*.md"))
        for file in files:
            for url in extract_urls(file.read_text(encoding="utf-8", errors="ignore")):
                found.setdefault(url, []).append(str(file.relative_to(root)))
    return found


def check_url(url: str, opener=urlopen, timeout: float = 15.0) -> int | None:
    for method in ("HEAD", "GET"):
        request = Request(url, method=method, headers={"User-Agent": "agent-migrations-link-check"})
        try:
            with opener(request, timeout=timeout) as response:
                return response.status
        except HTTPError as error:
            try:
                if method == "HEAD" and error.code in (403, 405):
                    continue
                return error.code
            finally:
                error.close()
        except (URLError, TimeoutError, OSError):
            return None
    return None


def classify(status: int | None) -> str:
    if status in (404, 410):
        return "broken"
    if status is None or status >= 400:
        return "warning"
    return "ok"


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    urls = collect_urls(root)
    broken = []
    for url in sorted(urls):
        status = check_url(url)
        result = classify(status)
        if result != "ok":
            print(f"{result}: {status or 'no response'} {url} (in {', '.join(urls[url])})")
        if result == "broken":
            broken.append(url)
    print(f"Checked {len(urls)} external links; {len(broken)} broken.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
