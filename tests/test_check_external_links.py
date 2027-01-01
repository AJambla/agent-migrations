import importlib.util
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_external_links.py"
SPEC = importlib.util.spec_from_file_location("check_external_links", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ExtractUrlsTest(unittest.TestCase):
    def test_extracts_dedupes_and_strips_punctuation(self):
        text = "See https://docs.python.org/3/, and (https://docs.python.org/3/)."
        self.assertEqual(MODULE.extract_urls(text), ["https://docs.python.org/3/"])

    def test_skips_placeholder_hosts(self):
        text = "https://example.com/a http://localhost:8000/b https://real.test/c"
        self.assertEqual(MODULE.extract_urls(text), ["https://real.test/c"])


class CollectUrlsTest(unittest.TestCase):
    def test_collects_links_from_top_level_markdown_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(MODULE.collect_urls(root), {})

            expected = {}
            for name in ("README.md", "CONTRIBUTING.md", "AGENTS.md", "CHANGELOG.md", "KNOWN_LIMITATIONS.md"):
                url = f"https://real.test/{name}"
                (root / name).write_text(f"[Link]({url})", encoding="utf-8")
                expected[url] = [name]

            self.assertEqual(MODULE.collect_urls(root), expected)


class ClassifyTest(unittest.TestCase):
    def test_only_dead_links_fail(self):
        self.assertEqual(MODULE.classify(200), "ok")
        self.assertEqual(MODULE.classify(404), "broken")
        self.assertEqual(MODULE.classify(410), "broken")
        self.assertEqual(MODULE.classify(403), "warning")
        self.assertEqual(MODULE.classify(None), "warning")

    def test_head_403_falls_back_to_get(self):
        methods = []
        errors = []

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def opener(request, timeout):
            methods.append(request.get_method())
            if request.get_method() == "HEAD":
                error = HTTPError(request.full_url, 403, "Forbidden", {}, None)
                self.addCleanup(error.close)
                errors.append(error)
                raise error
            return Response()

        self.assertEqual(MODULE.check_url("https://real.test/", opener=opener), 200)
        self.assertEqual(methods, ["HEAD", "GET"])
        self.assertTrue(all(error.closed for error in errors))

    def test_non_fallback_http_error_is_closed(self):
        errors = []

        def opener(request, timeout):
            error = HTTPError(request.full_url, 404, "Not Found", {}, None)
            self.addCleanup(error.close)
            errors.append(error)
            raise error

        self.assertEqual(MODULE.check_url("https://real.test/", opener=opener), 404)
        self.assertTrue(all(error.closed for error in errors))


if __name__ == "__main__":
    unittest.main()
