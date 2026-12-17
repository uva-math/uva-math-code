import subprocess
import unittest
from unittest.mock import patch

if __package__:
    from . import hooslist_fetch
else:
    import hooslist_fetch


class ChromeFetchTest(unittest.TestCase):
    def fetch(self, stdout):
        result = subprocess.CompletedProcess(["osascript"], 0, stdout, "")
        with (patch.object(hooslist_fetch, "ensure_chrome_running"),
              patch.object(hooslist_fetch, "_keep_behind"),
              patch.object(subprocess, "run", return_value=result)):
            return hooslist_fetch.fetch_sections(term="1272", chrome=True)

    def test_ok_keeps_all_anchors(self):
        doc = self.fetch('ok\n<a class="js-section-link" data-classnumber="12345"></a>\n'
                         '<a class="js-section-link" data-classnumber="12346"></a>\n')
        self.assertEqual([s["class_number"] for s in doc["sections"]], ["12345", "12346"])

    def test_challenged(self):
        with self.assertRaises(SystemExit) as err:
            self.fetch("challenged\n")
        message = str(err.exception)
        self.assertIn("Cloudflare's challenge did not clear within 30 s", message)
        self.assertIn("Open https://hooslist.virginia.edu/1272/Group/Mathematics "
                      "once in Chrome and rerun", message)
        self.assertNotIn("check the term code", message)

    def test_confirmed_zero(self):
        with self.assertRaisesRegex(SystemExit, "no sections found for term 1272 group "
                                    "Mathematics; check the term code"):
            self.fetch("zero\n")

    def test_empty_or_unrecognized_read(self):
        for stdout in ("", "\n", "unknown\n", "missing value\n", "ok\n\n",
                       "ok\n<html></html>\n", "zero\nunexpected\n"):
            with self.subTest(stdout=stdout):
                with self.assertRaisesRegex(SystemExit, "page read returned nothing") as err:
                    self.fetch(stdout)
                self.assertNotIn("check the term code", str(err.exception))


if __name__ == "__main__":
    unittest.main()
