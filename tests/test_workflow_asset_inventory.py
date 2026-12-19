"""Exercise the opt-in asset inventory with disposable, anonymous files."""
from __future__ import annotations

from contextlib import contextmanager, redirect_stdout
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/gamecaden/scripts"
sys.path.insert(0, str(SCRIPTS))
import asset_inventory as tool


class Inventory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "Workshop"
        self.root.mkdir()

    def put(self, name, data=b"abc"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def scan(self, *paths, **options):
        return tool.inventory(self.root, list(paths) or ["."], **options)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "asset_inventory.py"),
                               "--project-root", str(self.root), *args],
                              cwd=self.base, capture_output=True, timeout=30)

    def test_cli_works_without_project_setup_or_writes(self):
        self.put("images/tiles/灯.png", b"first")
        self.put("two copies/icon.png", b"first")
        self.put("unrequested/photos.jpg", b"another")

        def snapshot():
            return {p.relative_to(self.base): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                    for p in self.base.rglob("*")}

        before = snapshot()
        result = self.cli("--scope", "images", "--scope", "two copies/icon.png", "--duplicates")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(snapshot(), before)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["totals"]["paths"], 2)
        self.assertEqual(data["duplicates"]["groups"][0]["paths"],
                         ["images/tiles/灯.png", "two copies/icon.png"])
        self.assertNotIn("photos.jpg", str(data))
        self.assertNotIn("first", str(data))

    def test_scope_required_and_bad_requests_fail_closed(self):
        self.put("art/tile.png")
        self.put(".git/hidden")
        self.assertEqual(self.cli().returncode, 2)
        for scopes in ([], [""], [".."], [str(self.root)], ["art", "art"], [".", "art"],
                       ["art/tile.png", "art"], [".git"], [".git/hidden"], ["art/../art"]):
            with self.subTest(scopes=scopes), self.assertRaises(ValueError):
                tool.inventory(self.root, scopes)
        with self.assertRaises(ValueError):
            tool.inventory(".", ["art"])
        with self.assertRaises(ValueError):
            self.scan(top=0)
        result = self.cli("--scope", "missing")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "error")

    def test_physical_overlap_is_rejected_in_both_orders_before_walking(self):
        self.put("Art/sub/frame")
        self.put("mirror/sub/frame")
        original = Path.lstat

        def same_directory(path):
            if path.name == "mirror":
                return original(path.with_name("Art"))
            return original(path)

        with patch.object(Path, "lstat", same_directory), \
                patch.object(tool, "walk", side_effect=AssertionError("unexpected traversal")):
            for scopes in (("Art", "mirror"), ("Art", "mirror/sub"), ("mirror/sub", "Art"),
                           ("Art", "mirror/sub/frame"), ("mirror/sub/frame", "Art")):
                with self.subTest(scopes=scopes), self.assertRaisesRegex(ValueError, "non-overlapping"):
                    self.scan(*scopes)

    def test_native_case_rules_and_distinct_hard_link_names(self):
        original = self.put("Art/sub/frame")
        os.link(original, original.with_name("second"))
        alt = self.root / "art"
        if alt.exists() and alt.samefile(self.root / "Art"):
            for scopes in (("Art", "art"), ("Art", "art/sub"), ("art/sub", "Art"),
                           ("Art/sub/frame", "art/sub/frame"), ("Art/sub/frame", "Art/sub/FRAME")):
                with self.subTest(scopes=scopes), self.assertRaises(ValueError):
                    self.scan(*scopes)
        else:
            self.put("art/sub/frame", b"other")
            report = self.scan("Art", "art")
            self.assertEqual(report["totals"]["path_bytes"], 11)
            self.assertEqual(report["totals"]["identified_bytes"], 8)
        report = self.scan("Art/sub/frame", "Art/sub/second", duplicates=True)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["totals"]["path_bytes"], 6)
        self.assertEqual(report["totals"]["identified_bytes"], 3)
        self.assertEqual(report["totals"]["hardlink_aliases"], 1)
        self.assertEqual(report["duplicates"]["candidate_files"], 0)

    def test_default_uses_metadata_and_counts_working_paths(self):
        self.put(".git/objects/packed", b"x" * 400)
        self.put("addon/.git", b"gitdir: elsewhere")
        self.put("art/a.PNG", b"abc")
        self.put("art/extras/b.png", b"def")
        self.put(".hidden", b"")
        self.put("addon/intro.ogg", b"12345")
        with patch.object(tool, "fingerprint", side_effect=AssertionError("unexpected read")), \
                patch.object(os, "open", side_effect=AssertionError("unexpected file open")):
            report = self.scan()
        self.assertIsNone(report["duplicates"])
        self.assertEqual(report["duplicate_plan"], {
            "candidate_files": 2, "estimated_bytes": 6, "max_hash_bytes": None, "over_limit": False})
        self.assertEqual(report["totals"]["paths"], 4)
        self.assertEqual(report["totals"]["path_bytes"], 11)
        self.assertEqual(report["totals"]["empty_paths"], 1)
        self.assertEqual(report["skipped"]["counts"], {"git_metadata": 2})
        self.assertEqual(report["folders"]["items"][0], {"path": "art", "paths": 2, "path_bytes": 6})
        self.assertEqual(report["extensions"]["items"][0],
                         {"extension": ".png", "paths": 2, "path_bytes": 6})
        self.assertEqual(report["largest_paths"][0], {"path": "addon/intro.ogg", "bytes": 5})
        self.assertEqual(sum(x["path_bytes"] for x in report["folders"]["items"]), 11)
        self.assertEqual(self.scan("art")["folders"]["count"], 2)

    def test_hard_links_are_not_independent_copies(self):
        original = self.put("frames/first.png")
        alias = self.root / "reference.png"
        os.link(original, alias)
        report = self.scan(duplicates=True)
        self.assertEqual(report["totals"]["identified_files"], 1)
        self.assertEqual(report["totals"]["hardlink_aliases"], 1)
        self.assertEqual(report["totals"]["path_bytes"], 6)
        self.assertEqual(report["totals"]["identified_bytes"], 3)
        self.assertEqual(report["duplicates"]["candidate_files"], 0)
        self.put("other/copy.png")
        report = self.scan("frames", "reference.png", "other", duplicates=True)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["duplicates"]["hashed_files"], 2)
        self.assertEqual(report["duplicates"]["repeated_bytes"], 3)
        self.assertEqual(report["duplicates"]["groups"][0]["file_count"], 2)

    def test_late_alias_cannot_become_a_second_hash_candidate(self):
        first = self.put("original")

        def late_alias(*args):
            yield Path("original"), first.lstat()
            alias = self.root / "later"
            os.link(first, alias)
            yield Path("later"), alias.lstat()

        with patch.object(tool, "walk", late_alias):
            report = self.scan(duplicates=True)
        self.assertEqual(report["totals"]["identified_files"], 1)
        self.assertEqual(report["totals"]["hardlink_aliases"], 1)
        self.assertEqual(report["duplicates"]["candidate_files"], 0)

    def test_hashes_only_nonempty_size_peers_and_checks_content(self):
        for name, data in (("a", b"1"), ("b", b"2"), ("c", b"1"), ("d", b"unique"),
                           ("e", b""), ("f", b"")):
            self.put(name, data)
        with patch.object(tool, "fingerprint", wraps=tool.fingerprint) as hashed:
            report = self.scan(duplicates=True)
        self.assertEqual(hashed.call_count, 3)
        matches = report["duplicates"]
        self.assertEqual(matches["hashed_bytes"], 3)
        self.assertEqual(matches["group_count"], 1)
        self.assertEqual(matches["groups"][0]["paths"], ["a", "c"])
        self.assertEqual(matches["groups"][0]["sha256"], hashlib.sha256(b"1").hexdigest())

    def test_preview_distinguishes_cross_scope_peers_and_shared_identities(self):
        original = self.put("art/a")
        self.put("art/b", b"other")
        self.put("clips/c", b"xyz")
        os.link(original, self.root / "clips/alias")
        self.put("clips/zero", b"")
        self.put("art/empty", b"")
        with patch.object(os, "open", side_effect=AssertionError("opened a preview candidate")):
            preview = self.scan("art", "clips", top=1)
        self.assertEqual(preview["duplicate_plan"]["estimated_bytes"], 6)
        self.assertEqual(preview["duplicate_plan"]["candidate_files"], 2)
        self.assertEqual(preview["scopes"]["art"]["standalone_estimate"]["estimated_bytes"], 0)
        self.assertEqual(preview["scopes"]["clips"]["standalone_estimate"]["estimated_bytes"], 6)
        comparison = self.scan("clips", "art", duplicates=True)
        self.assertEqual(comparison["duplicate_plan"], preview["duplicate_plan"])
        self.assertEqual(comparison["scopes"], preview["scopes"])
        self.assertEqual(comparison["duplicates"]["hashed_bytes"], 6)
        self.assertEqual(comparison["duplicates"]["repeated_bytes"], 0)

    def test_limit_checks_combined_cost_before_any_content_read(self):
        self.put("art/frame", b"a" * 12)
        self.put("clips/frame", b"a" * 12)
        self.put("clips/small", b"z")
        self.put("clips/small2", b"z")
        with patch.object(os, "open", side_effect=AssertionError("exceeded budget")), \
                patch.object(tool, "compare", side_effect=AssertionError("started comparison")):
            result = self.scan("art", "clips", duplicates=True, max_hash_bytes=25, top=1)
        self.assertEqual(result["status"], "partial")
        self.assertIsNone(result["duplicates"])
        self.assertEqual(result["duplicate_plan"], {
            "candidate_files": 4, "estimated_bytes": 26, "max_hash_bytes": 25, "over_limit": True})
        self.assertEqual(result["scopes"]["art"]["standalone_estimate"]["estimated_bytes"], 0)
        self.assertEqual(result["scopes"]["clips"]["standalone_estimate"]["estimated_bytes"], 2)
        self.assertEqual(result["totals"]["path_bytes"], 26)
        self.assertFalse(result["errors"]["counts"])

    def test_at_limit_walks_each_directory_once_and_hashes_each_candidate_once(self):
        original = self.put("art/a")
        os.link(original, self.root / "art/b")
        self.put("clips/c")
        self.put("clips/d", b"unique")
        with patch.object(os, "scandir", wraps=os.scandir) as scan, \
                patch.object(tool, "fingerprint", wraps=tool.fingerprint) as hashed:
            result = self.scan("art", "clips", duplicates=True, max_hash_bytes=6)
        self.assertEqual(scan.call_count, 2)
        self.assertEqual(hashed.call_count, 2)
        self.assertEqual(result["status"], "ok")
        self.assertFalse(result["duplicate_plan"]["over_limit"])
        self.assertEqual(result["duplicates"]["hashed_bytes"], 6)
        self.assertEqual(result["duplicates"]["repeated_bytes"], 3)

    def test_zero_limit_distinguishes_no_candidates_from_deferred_comparison(self):
        self.put("one")
        args = ("--scope", ".", "--duplicates", "--max-hash-bytes", "0")
        first = self.cli(*args)
        self.assertEqual(first.returncode, 0)
        self.assertEqual(json.loads(first.stdout)["duplicates"]["hashed_files"], 0)
        self.put("new")
        second = self.cli(*args)
        self.assertEqual(second.returncode, 2)
        data = json.loads(second.stdout)
        self.assertIsNone(data["duplicates"])
        self.assertTrue(data["duplicate_plan"]["over_limit"])
        self.assertEqual(data["duplicate_plan"]["estimated_bytes"], 6)

    def test_limit_rejects_invalid_requests_before_scanning(self):
        with patch.object(tool, "walk", side_effect=AssertionError("unexpected traversal")):
            with self.assertRaises(ValueError):
                self.scan(max_hash_bytes=100)
            for limit in (-1, 1.5, True):
                with self.subTest(limit=limit), self.assertRaises(ValueError):
                    self.scan(duplicates=True, max_hash_bytes=limit)
        self.assertEqual(self.cli("--scope", ".", "--max-hash-bytes", "10").returncode, 2)

    def test_new_peer_changes_estimate_even_for_previously_unique_files(self):
        self.put("first", b"abc")
        self.put("second", b"1234")
        previous = self.scan()
        self.assertEqual(previous["duplicate_plan"]["estimated_bytes"], 0)
        self.put("third", b"xyz")
        with patch.object(tool, "fingerprint", side_effect=AssertionError("used old estimate")):
            result = self.scan(duplicates=True, max_hash_bytes=3)
        self.assertEqual(result["duplicate_plan"]["estimated_bytes"], 6)
        self.assertTrue(result["duplicate_plan"]["over_limit"])
        self.assertIsNone(result["duplicates"])

    def test_display_limit_does_not_truncate_totals(self):
        for n in range(3):
            self.put(f"group{n}/small", b"abc")
            self.put(f"group{n}/large", b"z" * 30)
        data = self.scan(duplicates=True, top=1)
        self.assertEqual(data["folders"]["count"], 3)
        self.assertEqual(len(data["folders"]["items"]), 1)
        self.assertEqual(len(data["largest_paths"]), 1)
        self.assertEqual(data["duplicates"]["group_count"], 2)
        self.assertEqual(data["duplicates"]["repeated_bytes"], 66)
        groups = data["duplicates"]["groups"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["repeated_bytes"], 60)
        self.assertEqual(groups[0]["file_count"], 3)
        self.assertEqual(len(groups[0]["paths"]), 2)

    def test_scan_failure_is_partial_with_other_scopes_preserved(self):
        self.put("closed/hidden")
        self.put("open/visible")
        original = os.scandir

        def limited(path):
            if path.name == "closed":
                raise PermissionError
            return original(path)

        with patch.object(os, "scandir", limited), redirect_stdout(io.StringIO()) as out:
            code = tool.main(["--project-root", str(self.root), "--scope", "closed", "--scope", "open"])
        self.assertEqual(code, 2)
        data = json.loads(out.getvalue())
        self.assertEqual(data["status"], "partial")
        self.assertEqual(data["errors"]["counts"], {"PermissionError": 1})
        self.assertEqual(data["totals"]["paths"], 1)
        self.assertIn("closed", data["scopes"])

    def test_replacement_between_measurement_and_open_invalidates_match(self):
        self.put("a")
        self.put("b")
        replacement = self.base / "replacement"
        replacement.write_bytes(b"abc")
        original = tool.fingerprint

        def replace(path, expected):
            if path.name == "b":
                os.replace(replacement, path)
            return original(path, expected)

        with patch.object(tool, "fingerprint", replace):
            result = self.scan(duplicates=True)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["errors"]["counts"], {"Changed": 1})
        self.assertEqual(result["duplicates"]["hashed_files"], 1)
        self.assertEqual(result["duplicates"]["group_count"], 0)

    def test_change_while_reading_another_copy_invalidates_match(self):
        first = self.put("a")
        self.put("b")
        original = tool.fingerprint

        def change_peer(path, expected):
            if path.name == "b":
                first.write_bytes(b"edited")
            return original(path, expected)

        with patch.object(tool, "fingerprint", change_peer):
            result = self.scan(duplicates=True)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["duplicates"]["hashed_files"], 2)
        self.assertEqual(result["duplicates"]["group_count"], 0)
        self.assertEqual(result["errors"]["examples"], [{"path": "a", "reason": "Changed"}])

    def test_missing_identity_keeps_path_totals_without_claiming_copies(self):
        rows = [(Path(name), SimpleNamespace(st_size=6, st_ino=0)) for name in ("a", "b")]
        with patch.object(tool, "walk", return_value=rows):
            result = self.scan(duplicates=True)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["totals"]["path_bytes"], 12)
        self.assertEqual(result["totals"]["identified_bytes"], 0)
        self.assertEqual(result["totals"]["unidentified_paths"], 2)
        self.assertEqual(result["duplicates"]["candidate_files"], 0)

    def test_mutation_during_hash_is_not_counted(self):
        payload = b"x" * (1024 * 1024 + 3)
        self.put("a", payload)
        self.put("b", payload)
        original = os.fstat
        fdopen = os.fdopen
        reads = []
        changed = False

        @contextmanager
        def observed_reader(*args, **kwargs):
            self.assertEqual(kwargs["buffering"], 0)
            with fdopen(*args, **kwargs) as stream:
                def read(size):
                    self.assertGreater(size, 0)
                    self.assertLessEqual(size, 1024 * 1024)
                    chunk = stream.read(size)
                    reads.append(len(chunk))
                    return chunk
                yield SimpleNamespace(fileno=stream.fileno, read=read)

        def append_after_open(fd):
            nonlocal changed
            info = original(fd)
            if not changed:
                changed = True
                with (self.root / "a").open("ab") as stream:
                    stream.write(b"!")
            return info

        limit = len(payload) * 2
        with patch.object(os, "fstat", append_after_open), patch.object(os, "fdopen", observed_reader):
            report = self.scan(duplicates=True, max_hash_bytes=limit)
        self.assertEqual(sum(reads), limit)
        self.assertEqual(report["duplicate_plan"]["estimated_bytes"], limit)
        self.assertEqual(report["duplicates"]["hashed_bytes"], len(payload))
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["duplicates"]["repeated_bytes"], 0)
        self.assertEqual(report["errors"]["counts"], {"Changed": 1})

    def test_exclusion_types(self):
        for mode, device, attributes, reason in [
            (stat.S_IFLNK, 1, 0, "link_or_reparse_point"),
            (stat.S_IFREG, 1, stat.FILE_ATTRIBUTE_REPARSE_POINT, "link_or_reparse_point"),
            (stat.S_IFREG, 1, stat.FILE_ATTRIBUTE_OFFLINE, "offline"),
            (stat.S_IFDIR, 2, 0, "other_device"),
            (stat.S_IFIFO, 1, 0, "special_file"),
        ]:
            info = SimpleNamespace(st_mode=mode, st_dev=device, st_file_attributes=attributes)
            self.assertEqual(tool.excluded(info, 1), reason)

    def make_link(self, link, target):
        if os.name == "nt":
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)],
                           creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True, check=True)
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(target, target_is_directory=True)

    def test_linked_tree_and_explicit_linked_ancestors_are_rejected(self):
        external = self.base / "outside"
        (external / "nested").mkdir(parents=True)
        (external / "nested/input").write_bytes(b"abc")
        self.put("local")
        link = self.root / "redirect"
        self.make_link(link, external)
        if os.name != "nt":
            (self.root / "local-alias").symlink_to(external / "nested/input")
            try:
                os.mkfifo(self.root / "pipe")
            except OSError as error:
                # Some mounted volumes support links but cannot create FIFOs.
                if error.errno != errno.ENOTSUP:
                    raise
        data = self.scan(duplicates=True)
        self.assertEqual(data["totals"]["paths"], 1)
        self.assertGreater(data["skipped"]["counts"]["link_or_reparse_point"], 0)
        if (self.root / "pipe").exists():
            self.assertEqual(data["skipped"]["counts"]["special_file"], 1)
        self.assertEqual(data["duplicates"]["hashed_files"], 0)
        with self.assertRaises(ValueError):
            self.scan("redirect/nested")
        with self.assertRaises(ValueError):
            tool.inventory(link / "nested", ["."])

    def test_directory_replaced_before_hash_remains_out_of_scope(self):
        self.put("first")
        self.put("art/second")
        original = tool.compare

        def substitute(*args):
            folder = self.root / "art"
            relocated = self.base / "moved"
            folder.rename(relocated)
            self.make_link(folder, relocated)
            return original(*args)

        with patch.object(tool, "compare", substitute):
            report = self.scan(duplicates=True)
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["duplicates"]["group_count"], 0)

    @unittest.skipUnless(os.name == "nt", "Windows extended paths and aliases")
    def test_windows_deep_paths_and_ambiguous_names(self):
        physical = Path("\\\\?\\" + str(self.root))
        folder = physical
        for _ in range(10):
            folder /= "tiles" * 6
            folder.mkdir()
            self.addCleanup(folder.rmdir)
        nested = folder / "nested.png"
        nested.write_bytes(b"abc")
        self.addCleanup(nested.unlink)
        self.put("first")
        result = self.scan(duplicates=True)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["duplicates"]["group_count"], 1)
        for name in ["first:more", "first.", "first ", "C:first", ".git."]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.scan(name)
        with patch.object(Path, "resolve", return_value=physical / "alternative"):
            with self.assertRaises(ValueError):
                self.scan("first")


if __name__ == "__main__":
    unittest.main()
