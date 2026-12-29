"""Offline tests. No Unity process, workstation input, or network required."""
import json
import os
from pathlib import Path
import tempfile
import unittest
import struct
import zlib

import plans
import unity_qa as qa


def png(width=1, height=1):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind+data)))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0\1\2\3"))
            + chunk(b"IEND", b""))


class QA(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.workspace = self.root / "新工作 目录"
        self.source = self.root / "Source"
        for tree in qa.TREES:
            (self.source / tree).mkdir(parents=True)
        self.version = "2022.3.62f2"
        (self.source / "ProjectSettings/ProjectVersion.txt").write_text(
            "m_EditorVersion: " + self.version, encoding="ascii")
        qa.write_json(self.source / "Packages/manifest.json",
                      {"dependencies": {"com.unity.ugui": "1.0.0"}})
        self.scene = "Assets/Example.unity"
        (self.source / self.scene).write_text("fixture", encoding="ascii")
        self.file = self.root / "plan.json"
        self.route = {"width": 800, "height": 600, "scene": self.scene,
                      "steps": [{"op": "wait", "target": "Canvas/继续"}, {"op": "shot", "name": "end"}]}

    def route_file(self):
        self.file.write_text(json.dumps(self.route, ensure_ascii=False), encoding="utf-8-sig")
        return self.file

    def test_sample(self):
        qa.install(self.workspace, demo_version=self.version)
        info, cfg = qa.check(self.workspace, None)
        self.assertTrue(info["demo"])
        self.assertEqual([step["vk"] for step in cfg["steps"] if step["op"] == "key"], [32])
        self.assertEqual([s["name"] for s in cfg["steps"] if s["op"] == "shot"], ["before", "after"])

    def test_copy_and_check(self):
        (self.source / "Library").mkdir()
        (self.source / "Assets/.svn").mkdir()
        qa.install(self.workspace, source=self.source)
        project = self.workspace / "Project"
        self.assertFalse((project / "Assets/.svn").exists())
        self.assertFalse((project / "Library").exists())
        self.assertFalse((self.source / qa.PLUGIN).exists())
        info, _ = qa.check(self.workspace, self.route_file())
        self.assertFalse(info["demo"])
        (project / self.scene).write_text("changed", encoding="ascii")
        self.assertEqual((self.source / self.scene).read_text(encoding="ascii"), "fixture")
        with self.assertRaises(ValueError):
            qa.install(self.workspace, source=self.source)
        (project / qa.PLUGIN / "Editor/Runner.cs").write_text("drift", encoding="utf-8")
        with self.assertRaises(ValueError):
            qa.check(self.workspace, self.file)

    def test_no_nested_or_external_source(self):
        with self.assertRaises(ValueError):
            qa.install(self.source / "Assets/Copy", source=self.source)
        with self.assertRaises(ValueError):
            qa.install(self.workspace, demo_version="2022.3.62f2\nbad")
        packages = self.source / "Packages/manifest.json"
        packages.write_text('{"dependencies":{"com.unity.ugui":"file:../x"}}', encoding="ascii")
        with self.assertRaises(ValueError):
            qa.install(self.workspace, source=self.source)
        self.assertFalse(self.workspace.exists())

    def test_no_implicit_steps(self):
        self.file.write_text('{"width":800,"width":900}', encoding="ascii")
        with self.assertRaises(ValueError):
            plans.load(self.file)
        cases = [
            dict(op="exec", code="x"), dict(op="move", target="T", x=0),
            dict(op="move", target="T", x=-1, y=1), dict(op="move", target="T", x=1, y=600),
            dict(op="shot", name="../x"), dict(op="shot", name="END"),
            dict(op="wait", target="T", timeout=True), dict(op="up", target="T"),
            dict(op="down", target="T"), dict(op="click", target="T", button="middle"),
            dict(op="key", key="F4"), dict(op="wheel", target="T", ticks=0),
            dict(op="wait", target="T", state="text"), dict(op="pause", ms=-1),
            dict(op="wait", target="T", ignored=True)]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                self.route["steps"][0] = case
                plans.plan(self.route_file(), self.source, False)

    def test_scene_traversal(self):
        for scene in ("../menu.unity", "Assets/../x.unity", "Assets//Scene.unity", "Assets/abc.txt"):
            self.route["scene"] = scene
            with self.subTest(scene=scene), self.assertRaises(ValueError):
                plans.plan(self.route_file(), self.source, False)

    def test_receipt(self):
        folder = self.root / "abc"
        folder.mkdir()
        cfg = dict(unity=self.version, desktop="UnityQA_abc", width=1, height=1,
                   steps=[{"op": "shot", "name": "a"}])
        result = dict(unity=self.version, desktop=cfg["desktop"], run="abc", pid=42,
                      passed=True, stopped=True, completed=1)
        with self.assertRaises(ValueError):
            qa.verify(folder, cfg, 42, 0)
        qa.write_json(folder / "result.json", result)
        image = folder / "001-a.png"
        with self.assertRaises(ValueError):
            qa.verify(folder, cfg, 42, 0)
        image.write_bytes(png())
        self.assertEqual(qa.verify(folder, cfg, 42, 0), {"001-a.png": qa.digest(image)})
        for pid, code in ((43, 0), (42, 5)):
            with self.assertRaises(ValueError):
                qa.verify(folder, cfg, pid, code)
        for key, value in [("run", "old"), ("desktop", "Default"), ("completed", 0),
                           ("passed", False), ("stopped", False), ("unity", "other")]:
            (folder / "result.json").write_text(json.dumps(dict(result, **{key: value})), encoding="utf-8")
            with self.subTest(field=key), self.assertRaises(ValueError):
                qa.verify(folder, cfg, 42, 0)

    def test_event_receipts(self):
        folder = self.root
        cfg = {"steps": [{"op": "map", "name": "ui"}, {"op": "wait", "state": "active"}],
               "width": 800, "height": 600}
        log = folder / "events.jsonl"
        rows = [{"step": 1, "message": "完成"}, {"step": 2, "message": "状态已匹配 active"},
                {"step": 2, "message": "完成"}]

        def events(items):
            log.write_text("\n".join(json.dumps(r) for r in items), encoding="utf-8")

        events(rows)
        file = folder / "001-ui.controls.json"
        view = {"width": 800, "height": 600, "nodes": [{"path": "Canvas/Btn"}]}
        qa.write_json(file, view)
        self.assertEqual(qa.evidence(folder, cfg), {file.name: qa.digest(file)})
        for bad in (rows[:-1], rows[1:], rows[::2], rows + rows):
            events(bad)
            with self.assertRaises(ValueError):
                qa.evidence(folder, cfg)
        events(rows)
        file.write_text(json.dumps(dict(view, nodes=[])), encoding="utf-8")
        with self.assertRaises(ValueError):
            qa.evidence(folder, cfg)

    def test_map_and_example(self):
        self.route["steps"] = [{"op": "map", "name": "ui"}]
        plans.plan(self.route_file(), self.source, False)
        self.route["steps"].append({"op": "shot", "name": "UI"})
        with self.assertRaises(ValueError):
            plans.plan(self.route_file(), self.source, False)
        (self.source / "Assets/Settings.unity").touch()
        example = plans.plan(qa.ROOT / "assets/example.json", self.source, False)
        self.assertEqual([s["op"] for s in example["steps"]], ["wait", "map", "shot", "click", "wait", "shot"])

    def test_demo_identity(self):
        qa.install(self.workspace, source=self.source)
        marker = self.workspace / qa.MARKER
        info = qa.load(marker)
        for invalid in (True, "0", 0):
            marker.write_text(json.dumps(dict(info, demo=invalid)), encoding="utf-8")
            with self.assertRaises(ValueError):
                qa.check(self.workspace, None)

    def test_png(self):
        for data in [b"not a PNG", png()[:-1], png(2), png()[:-1]+b"\x01"]:
            self.file.write_bytes(data)
            with self.assertRaises(ValueError):
                qa.validate_png(self.file, 1, 1)

    @unittest.skipUnless(os.name == "nt", "Windows")
    def test_exclusive_lease(self):
        qa.install(self.workspace, demo_version=self.version)
        with qa.lease(self.workspace):
            with self.assertRaises(OSError), qa.lease(self.workspace):
                self.fail("concurrent lease")
        with qa.lease(self.workspace):
            pass
        temp = self.workspace / "Project/Temp"
        temp.mkdir()
        (temp / "UnityLockfile").touch()
        with self.assertRaises(ValueError), qa.lease(self.workspace):
            self.fail("open editor")


if __name__ == "__main__":
    unittest.main()
