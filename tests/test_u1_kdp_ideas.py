"""U1-A: the book ideas are complete, dated, and every search phrase was really seen."""
import json
import re
import unittest
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent.parent / "specs/books/ideas.json").read_text(encoding="utf-8"))


def norm(text):
    return " " + re.sub(r"[^a-z0-9]+", " ", text.lower().replace("'", "")) + " "


class Ideas(unittest.TestCase):
    def test_thirty_ideas_with_sources_and_no_search_numbers(self):
        self.assertGreaterEqual(len(DATA["ideas"]), 30)
        for idea in DATA["ideas"]:
            for field in ("buyer", "when", "crowded", "better", "seen", "phrases"):
                self.assertTrue(idea[field], (idea["key"], field))
            for seen in idea["seen"]:
                self.assertTrue(seen["url"].startswith("https://www.amazon.com/"))
                self.assertRegex(seen["read"], r"^2026-12-\d\d$")
            self.assertNotRegex(json.dumps(idea).lower(), r"searches (a|per) month|search volume|sales rank")

    def test_every_phrase_was_seen_in_a_title(self):
        for idea in DATA["ideas"]:
            titles = [norm(s["title"]) for s in idea["seen"]]
            for phrase in idea["phrases"]:
                self.assertIn(len(phrase.split()), (2, 3), phrase)
                self.assertTrue(any(norm(phrase) in t for t in titles), (idea["key"], phrase))

    def test_twelve_picks_four_for_2027_first(self):
        picks = sorted((i for i in DATA["ideas"] if i["pick"]), key=lambda i: i["pick"])
        self.assertEqual([i["pick"] for i in picks], list(range(1, 13)))
        self.assertEqual([i["dated"] for i in picks], [True] * 4 + [False] * 8)
        self.assertTrue(all(len(i["phrases"]) == 7 for i in picks))
        self.assertFalse(any(re.search(r"password|medical", json.dumps(i).lower()) for i in picks))


if __name__ == "__main__":
    unittest.main()
