"""Offline regression tests for the vf-rec release checks."""

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "screencast"))
import rec2video as rec  # noqa: E402
import delivery  # noqa: E402


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.pj = self.base / "project.json"
        self.folder = self.base / "out" / "Demo"
        self.folder.mkdir(parents=True)
        self.copy = self.folder / "publish.md"
        self.title = "十种语言实测"
        self.copy.write_text(
            "# 十种语言实测｜横评\n\n第一段\n\n第二段\n\n#测试 #编程\n\n## 资料\n内部备注",
            "utf8",
        )
        self.proj = dict(
            name="Demo",
            title=self.title,
            bgm={"off": True},
            video={"src": "screen-edit.mp4"},
            segments=[{"sub": self.title}],
        )
        rec.save(self.pj, self.proj)
        self.args = argparse.Namespace(
            project=self.pj,
            bgm="auto",
            bgm_file=None,
            preview=None,
            force=False,
            render_only=False,
        )

    def test_publish(self):
        title, intro, tags = delivery.publish_copy(self.copy, self.title)
        self.assertEqual(title, self.title + "｜横评")
        self.assertEqual(intro, "第一段\n\n第二段")
        self.assertEqual(tags, "#测试 #编程")

    def test_incomplete_copy(self):
        for content in [
            "无标题",
            "# 另一条视频\n内容\n#编程",
            "# 十种语言实测\n#标签",
            "# 十种语言实测\n简介\n#编程",
            "# 十种语言实测\n完整介绍\n## 章节\n#不算话题",
        ]:
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.copy.write_text(content, "utf8")
                delivery.publish_copy(self.copy, self.title)

    def test_all_missing_files_reported(self):
        with self.assertRaises(ValueError) as err:
            delivery.check_package(self.base, self.base / "missing.mp4", self.title)
        for item in ("missing.mp4", "publish.md", "16x9", "4x3", "3x4", "9x16"):
            self.assertIn(item, str(err.exception))

    def test_reject_wrong_ratio(self):
        with patch.object(
            delivery,
            "media_streams",
            return_value=[dict(codec_name="png", width=1920, height=1080)],
        ):
            with self.assertRaisesRegex(ValueError, "3x4"):
                delivery.check_cover(self.base / "cover-3x4.png", "3x4")

    def test_guard_music(self):
        for cfg in ({}, {"src": "missing.mp3"}, {"src": "project.json", "volume": 0}):
            with self.assertRaises(ValueError):
                delivery.check_music(self.base, cfg)
        self.assertIn("关闭", delivery.check_music(self.base, {"off": True}))

    def test_quiet_intro(self):
        import wave

        with wave.open(str(self.base / "silence.wav"), "wb") as track:
            track.setparams((1, 2, 8000, 0, "NONE", ""))
            track.writeframes(bytes(48000))
        with self.assertRaisesRegex(ValueError, "过静"):
            delivery.check_music(self.base, {"src": "silence.wav"})

    def test_hook_mismatch(self):
        rec.save(self.pj, dict(self.proj, segments=[{"sub": "无关的第一句"}]))
        with (
            patch.object(delivery, "check_package", return_value="ready"),
            self.assertRaises(SystemExit),
        ):
            rec.cmd_check(self.args, inventory=False)

    def test_render_only_and_preview_do_not_claim_delivery(self):
        with (
            patch.object(rec, "music_inventory"),
            patch.object(rec, "tool"),
            patch.object(rec, "cmd_check") as check,
        ):
            for preview in [None, 2]:
                self.args.preview, self.args.render_only = preview, not preview
                name = "Demo-preview.mp4" if preview else "Demo.mp4"
                (self.folder.parent / name).write_bytes(b"test")
                rec.cmd_build(self.args)
            check.assert_not_called()

    def test_build_enforces_package(self):
        previous = self.folder / "Demo.mp4"
        previous.write_bytes(b"previous")
        (self.folder.parent / "Demo.mp4").write_bytes(b"render")
        with (
            patch.object(rec, "music_inventory"),
            patch.object(rec, "tool"),
            self.assertRaises(SystemExit),
        ):
            rec.cmd_build(self.args)
        self.assertEqual(previous.read_bytes(), b"previous")

    def test_explicit_off_persists(self):
        self.args.bgm = "off"
        with patch.object(rec, "music_inventory"):
            rec.prepare_music(
                self.args, self.pj, dict(self.proj, bgm={"src": "old.wav"})
            )
        self.assertEqual(
            json.loads(self.pj.read_text("utf8"))["bgm"], dict(src="", off=True)
        )
