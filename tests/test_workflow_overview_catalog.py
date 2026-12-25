"""Anonymous project coverage for media catalog scope, updates and identity."""
from argparse import Namespace
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/gamecaden"
sys.path.insert(0, str(PACKAGE / "scripts"))
import review_entry
from overview_actions import ActionError, CURRENT_PLATFORM
from overview_catalog import preview_source
from overview_entry import OverviewSession, PreparedEntry, prepare
from test_workflow_overview_entry import free_port, REPORT
from overview_sources import SourceError


def register_catalog(root, targets, *, older=False, scoped=False):
    entry = root / "deliveries/entries/review"
    preview = root / "preview.png"
    # One tiny local image, independent of graphics or game engines.
    import base64
    preview.write_bytes(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))
    sha = hashlib.sha256(preview.read_bytes()).hexdigest()
    document = {"schema": "gamecaden.review-manifest.v1",
                "review": {"id": "river", "title": "River", "language": "en"},
                "groups": [{"id": "cards", "label": "Cards"}, {"id": "other", "label": "Reference"}],
                "items": [
                    {"id": "old", "title": "Old reference", "group": "other", "reviewPolicy": "reference",
                     "candidates": [{"id": "prev", "media": {"kind": "data", "fields": {"v": "1"}}}]},
                    {"id": "sign & A", "title": "Landing sign", "group": "cards", "meta": {"note": "For comparison"},
                     "candidates": [{"id": "C-001", "label": "Before", "sha256": sha,
                                      "media": {"kind": "image", "url": "preview.png"}},
                                     {"id": "green #2", "label": "After", "sha256": sha,
                                      "media": {"kind": "image", "url": "preview.png"}}]},
                    {"id": "q", "question": {"position": "Check", "options": ["Yes"], "impact": "Test"}}]}
    if scoped:
        document["items"][1]["reviewRequest"] = {"kind": "experience"}
        document["items"][1]["candidates"][0]["reviewPolicy"] = "reference"
        document["items"][2]["reviewRequest"] = {"kind": "decision"}
    (root / "review.json").write_text(json.dumps(document), encoding="utf-8")
    review_entry.prepare(Namespace(root=root, manifest=root / "review.json", entry=entry, port=free_port(),
                                   idle_seconds=40, platform=CURRENT_PLATFORM))
    if older:
        cfg = entry / review_entry.CONFIG
        contents = json.loads(cfg.read_bytes())
        contents["toolkit"] = {"version": "0.1.0", "digest": "1" * 64}
        cfg.write_text(json.dumps(contents), encoding="utf-8")
    manifest = entry / review_entry.MANIFEST
    target = {"id": "river", "title": "River", "entry": "deliveries/entries/review", "item": "old",
              "candidate": "prev", "current": True, "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest()}
    targets["review"] = [target, dict(target, id="link", current=False, asset="A-001", item="sign & A", candidate="C-001")]
    return entry


class CatalogTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "project"
        shutil.copytree(PACKAGE / "examples/v1/project", self.root)
        targets = {"schema": "gamecaden.overview-targets.v1"}
        self.entry = register_catalog(self.root, targets, older=True)
        (self.root / "targets.json").write_text(json.dumps(targets), encoding="utf-8")
        overview = prepare(Namespace(root=self.root, entry="deliveries/entries/overview", delivery_root="deliveries",
                           workspace="game-workflow/workspace.yaml", targets="targets.json", port=free_port(),
                           language="en", platform=CURRENT_PLATFORM))
        self.session = OverviewSession(PreparedEntry(overview["entry"]))
        with patch.object(self.session.actions, "load_review", wraps=self.session.actions.load_review) as load:
            self.snapshot = self.session.overview()
            self.assertEqual(load.call_count, 1)
        self.rev = self.snapshot["revision"]
        self.catalog = self.session.catalog("river", self.rev)
        self.key = self.catalog["items"][0]["candidates"][1]["key"]

    def test_catalog_does_not_invent_ledger_records_and_opens_exact_version(self):
        target = self.snapshot["tools"]["review"][0]
        self.assertTrue(target["clientMismatch"])
        self.assertEqual(target["catalog"]["version"], "0.1.0")
        self.assertEqual([self.catalog[k] for k in ("count", "groups", "versions")], [2, 2, 3])
        self.assertEqual(self.catalog["requestKinds"], {"reference": 1, "catalog": 2})
        self.assertEqual(self.catalog["requested"], 0)
        self.assertEqual(len(self.snapshot["sections"]["assets"]), 1)
        self.assertTrue(self.catalog["items"][1]["reference"])
        self.assertNotIn("preview.png", json.dumps(self.catalog))
        self.assertEqual(self.session.media("review-" + self.key, self.rev),
                         ((self.root / "preview.png").read_bytes(), "image/png"))
        with patch.object(review_entry, "ensure_entry", return_value={"url": "http://127.0.0.1:45000/kit",
                                                                       "reused": True}):
            result = self.session.launch("review", "river", self.rev, selection=self.key)
            self.assertEqual(parse_qs(urlsplit(result["url"]).fragment),
                             {"item": ["sign & A"], "candidate": ["green #2"]})
            default = self.session.launch("review", "river", self.rev)
            self.assertEqual(parse_qs(urlsplit(default["url"]).fragment)["item"], ["old"])
        self.session.actions.expected_toolkit = self.snapshot["toolkit"]
        self.assertEqual(self.session.refresh()["tools"]["review"][0]["code"], "review_incompatible")
        with self.assertRaises(ActionError):
            self.session.catalog("river", self.rev)

    def test_mismatched_or_stale_selections_do_not_launch(self):
        with patch.object(review_entry, "ensure_entry") as launch:
            for args in [("play", "river", self.rev, self.key), ("review", "link", self.rev, self.key),
                         ("review", "river", "old", self.key), ("review", "river", self.rev, "../preview.png")]:
                with self.assertRaises(ActionError):
                    self.session.launch(*args[:3], selection=args[3])
            for filename in (review_entry.CONFIG, review_entry.MANIFEST):
                path = self.entry / filename
                before = path.read_bytes()
                path.write_bytes(before + b" ")
                for action in (lambda: self.session.catalog("river", self.rev),
                               lambda: self.session.media("review-" + self.key, self.rev),
                               lambda: self.session.launch("review", "river", self.rev, selection=self.key)):
                    with self.assertRaises(ActionError):
                        action()
                path.write_bytes(before)
            launch.assert_not_called()

    def test_preview_checks_source_revision_and_missing_image_error(self):
        preview = self.root / "preview.png"
        image = preview.read_bytes()
        preview.unlink()
        with self.assertRaises(ActionError) as error:
            self.session.media("review-" + self.key, self.rev)
        self.assertEqual(error.exception.code, "review_changed")
        preview.write_bytes(image)
        report = self.root / REPORT
        report.write_bytes(report.read_bytes() + b" ")
        with self.assertRaises(SourceError):
            self.session.media("review-" + self.key, self.rev)

    def test_preview_limit_is_not_the_review_limit(self):
        with patch.object(review_entry, "ensure_entry", return_value={"url": "http://127.0.0.1:45000/kit",
                                                                       "reused": True}), \
                patch("overview_catalog.MAX_IMAGE_BYTES", 2):
            with self.assertRaises(ActionError):
                self.session.media("review-" + self.key, self.rev)
            result = self.session.launch("review", "river", self.rev, selection=self.key)
            self.assertIn("candidate=green", result["url"])

    def test_client_change_preserves_catalog_identity_but_invalidates_handles(self):
        config = self.entry / review_entry.CONFIG
        config.write_bytes(config.read_bytes() + b" ")
        with self.assertRaises(ActionError):
            self.session.catalog("river", self.rev)
        refreshed = self.session.refresh()
        updated = self.session.catalog("river", refreshed["revision"])
        self.assertEqual(updated["key"], self.catalog["key"])
        self.assertNotEqual(updated["clientRevision"], self.catalog["clientRevision"])
        with self.assertRaises(ActionError):
            self.session.launch("review", "river", refreshed["revision"], selection=self.key)

    def test_declared_media_only_and_no_image_substitution(self):
        (self.root / "preview.png").write_bytes(b"\x89PNG\r\n\x1a\nchanged")
        with patch.object(review_entry, "ensure_entry") as launch:
            with self.assertRaises(ActionError):
                self.session.launch("review", "river", self.rev, selection=self.key)
            launch.assert_not_called()
        for handle in (self.key, "preview.png", self.catalog["items"][1]["candidates"][0]["key"]):
            with self.assertRaises(ActionError):
                self.session.media("review-" + handle, self.rev)
        for name in ("https://example.org/a.png", "file:///x.png", "//host/a.png", "x.svg",
                     "../../../../x.png", "/.git/x.png", "/.game-workflow-io/x.png", "a%5Cb.png"):
            self.assertIsNone(preview_source({"entry": "dir"}, {"sha256": "a"*64, "media": {"url": name, "kind": "image"}}))
        self.assertIsNone(preview_source({"entry": "dir"}, {"media": {"url": "a.png", "kind": "image"}}))
