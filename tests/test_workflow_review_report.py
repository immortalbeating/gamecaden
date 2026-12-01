import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/gamecaden/scripts"
sys.path.insert(0, str(SCRIPTS))
from review_report import read_review_items


class ReviewItemTable(unittest.TestCase):
    def test_localized_labels_and_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source file.md").write_text("# 原依据", encoding="utf-8")
            report = root / "review.md"
            report.write_text(
                "# 审阅\n\n~~~md\n## 示例 <!-- gamecaden:review:items -->\n~~~\n\n"
                "## 本轮事项 <!-- gamecaden:review:items -->\n\n"
                "| 条目 | 问题 | 立场 | 其他方案 | 依据 | 影响 |\n|---|---|---|---|---|---|\n"
                "| 关卡/01 | 哪边先开？ | AI 建议左侧 | 右侧<br>同时 | [依据](<source file.md#原依据>) | A\\|B |\n"
                "| 02 | 手感如何？ | | | [本轮](#审阅) | |\n", encoding="utf-8")
            first, second = read_review_items(root, report)
            self.assertEqual((first["id"], first["question"]["impact"]), ("关卡/01", "A|B"))
            self.assertEqual(first["question"]["options"], ["右侧", "同时"])
            self.assertEqual(first["refs"][0]["url"], "source%20file.md#原依据")
            self.assertEqual(second["refs"][0]["url"], "review.md#审阅")
            self.assertEqual(second["question"]["options"], [])

    def test_unmarked_legacy_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = root / "review.md"
            report.write_text("## AI decisions\n\n| Item | Decision |\n|---|---|\n| 01 | Keep |\n", encoding="utf-8")
            self.assertEqual(read_review_items(root, report), [])
