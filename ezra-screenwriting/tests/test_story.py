"""Regression for the new contract and legacy copy CLI."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_story", ROOT / "scripts/check_story.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class StoryContractTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "assets/story-contract.example.json").read_text(encoding="utf-8"))
        self.narration = {"duration": 24, "groups": [
            {"id": "g01", "start": 0, "end": 5, "chapter": "钩子", "lines": ["他来领取工钱，", "却空着手离开。"], "function": "钩子", "source": "转述 s1", "source_ids": ["s1"], "beat_id": "b1"},
            {"id": "g02", "start": 10, "end": 15, "chapter": "正文", "lines": ["他拒绝用沉默换取报酬。"], "function": "转折", "source": "转述 s2", "source_ids": ["s2"], "beat_id": "b2"},
            {"id": "g03", "start": 18, "end": 24, "chapter": "片尾", "lines": ["另一个人也开口了。"], "function": "收尾", "source": "转述 s3", "source_ids": ["s3"], "beat_id": "b3"}
        ]}

    def reviewed(self):
        self.data["review"] = {"status": "pass", "writer": "synthetic-writer", "reviewer": "synthetic-reviewer",
            "blind_retelling": "synthetic example test, not a real review",
            "source_audit": "synthetic test", "ending_audit": "synthetic test",
            "retained_hooks": "h1", "unresolved_blockers": []}
        return self.data

    def test_example_is_draft(self):
        errors, warnings = mod.validate(self.data)
        self.assertEqual([], errors)
        self.assertTrue(warnings)
        self.assertTrue(mod.validate(self.data, require_reviewed=True)[0])

    def test_reviewed_structure_and_narration(self):
        self.assertEqual([], mod.validate(self.reviewed(), self.narration, True)[0])

    def test_first_person_character_id_and_label(self):
        self.data["hooks"][1]["speaker_id"] = "invented"
        self.data["hooks"][1]["adaptation_label"] = False
        errors, _ = mod.validate(self.data)
        self.assertTrue(any("发声人物" in e for e in errors))
        self.assertTrue(any("改编须明确" in e for e in errors))

    def test_source_and_state(self):
        self.data["beats"][1]["after"] = self.data["beats"][1]["before"]
        self.data["beats"][1]["source_ids"] = ["bogus"]
        errors, _ = mod.validate(self.data)
        self.assertTrue(any("悬空引用" in e for e in errors))
        self.assertTrue(any("前后状态" in e for e in errors))
        self.assertTrue(any("核心事件" in e for e in errors))

    def test_future_cause_and_ending(self):
        self.data["beats"][0]["caused_by"] = ["b2"]
        self.data["ending"]["callback_beat"] = "missing"
        errors, _ = mod.validate(self.data)
        self.assertTrue(any("之前的展示节拍" in e for e in errors))
        self.assertTrue(any("结尾缺有效" in e for e in errors))

    def test_review_cannot_self_approve_or_hide_blocker(self):
        self.reviewed()["review"]["reviewer"] = "synthetic-writer"
        self.data["review"]["unresolved_blockers"] = ["fact mistake"]
        errors, _ = mod.validate(self.data, require_reviewed=True)
        self.assertTrue(any("不得等于" in e for e in errors))
        self.assertTrue(any("阻断" in e for e in errors))

    def test_missing_or_misbound_narration(self):
        self.reviewed()
        self.narration["groups"][1]["beat_id"] = "bogus"
        errors, _ = mod.validate(self.data, self.narration, True)
        self.assertTrue(any("无有效 beat_id" in e for e in errors))
        self.assertTrue(any("核心节拍 b2" in e for e in errors))

    def test_narration_source_and_first_person(self):
        self.reviewed()
        self.narration["groups"][0]["source_ids"] = ["s3"]
        self.narration["groups"][0]["voice"] = "第一人称改编"
        errors, _ = mod.validate(self.data, self.narration, True)
        self.assertTrue(any("原著引用未与节拍对应" in e for e in errors))
        self.assertTrue(any("第一人称必须标" in e for e in errors))

    def test_cli_legacy_and_new(self):
        with tempfile.TemporaryDirectory() as path:
            n = Path(path) / "n.json"
            c = Path(path) / "c.json"
            n.write_text(json.dumps(self.narration), encoding="utf-8")
            c.write_text(json.dumps(self.reviewed()), encoding="utf-8")
            cli = [sys.executable, str(ROOT/"scripts/check_copy.py"), str(n)]
            legacy = subprocess.run(cli, text=True, capture_output=True)
            current = subprocess.run(cli+["--story-contract", str(c)], text=True, capture_output=True)
            self.assertEqual(legacy.returncode, 0, legacy.stdout + legacy.stderr)
            self.assertEqual(current.returncode, 0, current.stdout + current.stderr)
            self.assertNotIn("偏离约 58%", current.stdout)
            self.assertNotIn("附近无 re-hook", current.stdout)
            self.data["review"]["status"] = "pending"
            c.write_text(json.dumps(self.data), encoding="utf-8")
            failed = subprocess.run(cli+["--story-contract", str(c)], text=True, capture_output=True)
            self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)


if __name__ == "__main__":
    unittest.main()
