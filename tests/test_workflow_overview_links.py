"""Read-only navigation from anonymous design records to local material."""
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from overview_links import evidence_bytes
from overview_sources import OverviewSources, SourceError, local_target
from test_workflow_overview_sources import FIXTURE


class OverviewLinksTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "project"
        shutil.copytree(FIXTURE, self.root)
        self.docs = self.root / "docs"
        self.docs.mkdir(exist_ok=True)
        self.plan = self.root / "game-workflow/roadmap.md"
        self.adapter = OverviewSources(self.plan.with_name("workspace.yaml"), self.root / "deliveries")
        self.image = b"\x89PNG\r\n\x1a\nsample"
        (self.docs / "gate.png").write_bytes(self.image)
        (self.docs / "run.mp4").write_bytes(b"\0\0\0\x10ftypisom1234")
        (self.docs / "notes.txt").write_text("Entry timing", encoding="utf-8")

    def roadmap(self, content):
        self.plan.write_text("# Current phase · Port\n## Current objective\nTry the crossing.\n\n"
                             "| Product outcome | Evidence | Gap |\n| --- | --- | --- |\n"
                             "| Crossing | " + content + " | Observe steering. |\n", encoding="utf-8")
        model = self.adapter.summary()
        return model, model["narrative"]["systems"][0].get("links", [])

    def test_one_hop_registered_document_and_checked_media(self):
        state, links = self.roadmap("[Work](tasks/T-002-feedback.md#acceptance-ab) "
                                    "[Gate](../docs/gate.png) [Video](../docs/run.mp4) [Note](../docs/notes.txt)")
        self.assertEqual([link["kind"] for link in links], ["task", "image", "video", "text"])
        work, image, video, note = links
        rev = state["revision"]
        self.assertEqual(work["fragment"], "acceptance-ab")
        self.assertEqual(self.adapter.read(work["id"], rev)["meta"]["id"], "T-002")
        self.assertEqual(self.adapter.media(image["id"], rev), (self.image, "image/png"))
        self.assertEqual(self.adapter.media(video["id"], rev)[1], "video/mp4")
        self.assertEqual(self.adapter.read(note["id"], rev)["text"], "Entry timing")
        self.assertFalse(any(row["kind"] == "evidence" for row in state["sections"]["design"]))
        for method, key in [(self.adapter.read, image["id"]), (self.adapter.media, note["id"]),
                            (self.adapter.media, "docs/gate.png"), (self.adapter.read, "../docs/notes.txt")]:
            with self.assertRaises(SourceError) as exc:
                method(key, rev)
            self.assertEqual(exc.exception.status, 404)

    def test_html_is_passive_and_child_media_depends_on_its_exact_parent(self):
        html = self.docs / "view.html"
        html.write_text('<h1>Crossing</h1><button>Click</button><script>doSomething()</script>'
                        '<style>bad</style><a href="gate.png">Side <b>view</b></a>'
                        '<a href="run.mp4">Replay</a><a href="notes.txt">Text</a>'
                        '<a href="https://example.invalid/run.mp4">Network</a>'
                        '<template><a href="extra.png">Template</a></template>', encoding="utf-8")
        state, links = self.roadmap("[View](../docs/view.html)")
        doc = self.adapter.read(links[0]["id"], state["revision"])
        self.assertEqual(doc["excerpt"], "Crossing")
        self.assertIn("doSomething()", doc["text"])
        self.assertEqual([row["label"] for row in doc["links"]], ["Side view", "Replay"])
        self.assertEqual(links[0]["media"], doc["links"])
        image = doc["links"][0]["id"]
        self.assertEqual(self.adapter.media(image, state["revision"])[0], self.image)
        html.write_text("<h1>Removed</h1>", encoding="utf-8")
        for method, key in [(self.adapter.media, image), (self.adapter.read, doc["id"])]:
            with self.assertRaises(SourceError) as exc:
                method(key, state["revision"])
            self.assertEqual(exc.exception.status, 409)
        newer = self.adapter.summary()
        self.assertNotEqual(state["revision"], newer["revision"])
        with self.assertRaises(SourceError):
            self.adapter.media(image, newer["revision"])

    def test_changed_media_and_source_changes_during_read_are_rejected(self):
        state, links = self.roadmap("[Picture](../docs/gate.png)")
        target = self.docs / "gate.png"
        target.write_bytes(self.image + b"other")
        with self.assertRaises(SourceError) as exc:
            self.adapter.media(links[0]["id"], state["revision"])
        self.assertEqual(exc.exception.code, "revision_conflict")
        self.assertNotEqual(self.adapter.summary()["revision"], state["revision"])
        new, links = self.roadmap("[Video](../docs/run.mp4)")

        def changed(*args):
            payload = evidence_bytes(*args)
            self.plan.write_text("# No references", encoding="utf-8")
            return payload

        with patch("overview_sources.evidence_bytes", side_effect=changed):
            with self.assertRaises(SourceError) as exc:
                self.adapter.media(links[0]["id"], new["revision"])
        self.assertEqual(exc.exception.status, 409)

    def test_examples_and_comment_blocks_do_not_authorize_links(self):
        self.plan.write_text("# Roadmap\nExplanation. <!--\n"
                             "| Product outcome | Evidence |\n| --- | --- |\n| Old | [Old](../docs/gate.png) |\n-->\n"
                             "    [Run](../docs/run.mp4)\n"
                             "~~~\n[X](../docs/run.mp4)\n~~~\n"
                             "## History\n[None](../docs/gate.png)\n"
                             "## Current phase · Port\n[Notes](../docs/notes.txt)\n", encoding="utf-8")
        model = self.adapter.summary()
        doc = next(row for row in model["sections"]["design"] if row["kind"] == "roadmap")
        self.assertEqual([link["label"] for link in doc["links"]], ["Notes"])
        self.assertNotIn("Old", [row["title"] for row in model["narrative"]["systems"]])

    def test_unsupported_files_and_nonlocal_targets_never_become_routes(self):
        for name in ("private/note.txt", ".internal/report.md", "bad.jpg", "run.js", "raw.json", "file.svg"):
            path = self.docs / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"sample")
        (self.root / "elsewhere.txt").write_bytes(b"other")
        too_large = self.docs / "large.txt"
        with too_large.open("wb") as out:
            out.truncate(2 * 1024 * 1024 + 1)
        targets = ("../docs/private/note.txt", "../docs/.internal/report.md", "../docs/bad.jpg",
                   "../docs/run.js", "../docs/file.svg", "../docs/raw.json", "../docs/large.txt",
                   "../docs/missing.md", "../elsewhere.txt", "../.git/info/refs.md")
        _, links = self.roadmap(" ".join(f"[File]({item})" for item in targets))
        self.assertEqual(links, [])
        for item in ("//example.invalid", "../../out.md", "file:///outside", "C:/notes.txt",
                     "../docs/gate.png?x", "%2fetc", "..%5Cdocs%5Cgate.png", "%252e%252e%252fdocs%252fgate.png",
                     "../docs/notes.txt:bad", "../docs/%00.txt", "../.git/sample.md", "../%2Egame-workflow-io/a.md"):
            self.assertIsNone(local_target("game-workflow/roadmap.md", item), item)

    def test_shared_children_and_nested_conditions_have_independent_bindings(self):
        for name in ("one", "two"):
            (self.docs / (name + ".html")).write_text('<a href="gate.png">Gate</a>', encoding="utf-8")
        state, links = self.roadmap("[View](../docs/one.html) [View](../docs/two.html) [Still](../docs/gate.png)")
        first, second, standalone = links[0]["media"][0]["id"], links[1]["media"][0]["id"], links[2]["id"]
        self.assertEqual(len({first, second, standalone}), 3)
        (self.docs / "two.html").unlink()
        with self.assertRaises(SourceError):
            self.adapter.media(second, state["revision"])
        for key in (first, standalone):
            self.assertEqual(self.adapter.media(key, state["revision"])[0], self.image)
        self.plan.write_text("# Roadmap\n## Current objective\nEnter.\n- [x] Route\n    - [ ] Controller\n",
                             encoding="utf-8")
        goal = self.adapter.summary()["narrative"]["objective"]
        self.assertEqual((goal["conditions_met"], goal["condition_count"]), (1, 2))
