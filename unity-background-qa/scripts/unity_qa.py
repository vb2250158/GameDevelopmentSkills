"""Create an isolated Unity copy, validate a plan, or run it on a private desktop."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import uuid
import zlib

from desktop import run_editor
from plans import load, plan, require

ROOT = Path(__file__).resolve().parents[1]
TREES = ("Assets", "Packages", "ProjectSettings")
PLUGIN = "Assets/UnityBackgroundQA"
MARKER = "background-qa.json"
VERSION = r"2022\.3\.\d+f\d+"


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def no_link(path):
    info = path.lstat()
    require(not stat.S_ISLNK(info.st_mode) and
            not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f"拒绝符号链接或联接 {path}")


def direct(path):
    path = Path(path).absolute()
    require(path == path.resolve() and ".." not in path.parts, f"使用实际路径 {path}")
    return path


def entries(folder, names):
    excluded = []
    for name in names:
        if name.lower() in (".git", ".svn", ".hg"):
            excluded.append(name)
        else:
            no_link(Path(folder) / name)
    return excluded


def version(project):
    text = (project / "ProjectSettings/ProjectVersion.txt").read_text(encoding="utf-8-sig")
    match = re.search(r"^m_EditorVersion: (\S+)", text, re.M)
    require(match and re.fullmatch(VERSION, match[1]), "当前工具支持 Unity 2022.3 正式版")
    return match[1]


def check_project(project):
    for name in TREES:
        no_link(project / name)
        require((project / name).is_dir(), f"缺少 {name}")
    for rel in ("ProjectSettings/ProjectVersion.txt", "Packages/manifest.json"):
        no_link(project / rel)
    packages = load(project / "Packages/manifest.json")["dependencies"]
    require(isinstance(packages, dict) and all(isinstance(v, str) for v in packages.values()),
            "包依赖清单格式错误")
    require("com.unity.ugui" in packages, "需要 com.unity.ugui")
    require(not any(v.lower().startswith("file:") for v in packages.values()),
            "先在隔离来源中嵌入本地 file: 包，避免指向副本之外")
    return version(project)


def templates():
    for branch in ("Runtime", "Editor"):
        for path in sorted((ROOT / "assets" / branch).glob("*.txt")):
            yield branch + "/" + path.stem, path


def install(workspace, source=None, demo_version=None):
    workspace = direct(workspace)
    require(not workspace.exists(), "请选择全新的工作目录，已有内容不会被覆盖")
    require(not workspace.is_relative_to(ROOT), "工作目录必须在技能之外")
    for ancestor in workspace.parents:
        require(not (ancestor / "Assets").is_dir() or not (ancestor / "ProjectSettings").is_dir(),
                "不要在 Unity 工程内建立工作目录")
    if source:
        source = direct(source)
        require(not workspace.is_relative_to(source), "目标不能在源工程内")
        baseline = check_project(source)
        require(not (source / "Assets/UnityBackgroundQA").exists() and
                not (source / "Assets/UnityBackgroundQA.meta").exists(), "源工程已含同名目录或元文件")
    else:
        require(demo_version and re.fullmatch(VERSION, demo_version), "需要准确的 2022.3 版本")
        baseline = demo_version
    workspace.mkdir(parents=True)
    project = workspace / "Project"
    project.mkdir()
    if source:
        for name in TREES:
            shutil.copytree(source / name, project / name, ignore=entries, copy_function=shutil.copyfile)
        require(check_project(project) == baseline, "复制期间版本变化")
    else:
        for name in TREES:
            (project / name).mkdir()
        (project / "ProjectSettings/ProjectVersion.txt").write_text(
            "m_EditorVersion: " + baseline + "\n", encoding="ascii")
        write_json(project / "Packages/manifest.json", {"dependencies": {
            "com.unity.ugui": "1.0.0", "com.unity.modules.imageconversion": "1.0.0"}})
    dest = project / PLUGIN
    dest.mkdir(parents=True)
    hashes = {}
    for name, template in templates():
        target = dest / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(template, target)
        hashes[name] = digest(target)
    require(set(hashes) == {"Editor/Runner.cs", "Editor/Actions.cs", "Editor/PrivateView.cs",
                            "Editor/ControlMap.cs", "Editor/BackgroundQA.Editor.asmdef",
                            "Runtime/QaInput.cs", "Runtime/DemoPanel.cs", "Runtime/BackgroundQA.Runtime.asmdef"},
            "测试工具模板缺失或含未知文件")
    (workspace / "runs").mkdir()
    write_json(workspace / MARKER, dict(schema=1, root=str(workspace), demo=not source,
                                       unity=baseline, plugin=hashes, source=str(source or "")))
    print(f"已创建独立副本 {project}", flush=True)


def check(workspace, route):
    no_link(workspace / MARKER)
    info = load(workspace / MARKER)
    require(info["schema"] == 1 and Path(info["root"]) == workspace, "工作目录标识不匹配")
    require(type(info["demo"]) is bool and isinstance(info["source"], str)
            and info["demo"] == (info["source"] == ""), "副本类型或来源错误")
    project = workspace / "Project"
    for path in [project, workspace / "runs", project / PLUGIN, project / PLUGIN / "Runtime", project / PLUGIN / "Editor"]:
        no_link(path)
    require(check_project(project) == info["unity"], "副本版本发生变化")
    scripts = {name: digest(p) for name, p in templates()}
    require(scripts and scripts == info["plugin"], "测试工具版本不同，请重建副本")
    for name, expected in scripts.items():
        file = project / PLUGIN / name
        no_link(file)
        require(digest(file) == expected, f"测试文件被修改 {name}")
    if not route:
        require(info["demo"], "自有工程需要 --plan")
        route = ROOT / "assets/demo.json"
    return info, plan(route, project, info["demo"])


def editor_version(editor):
    require(sys.platform == "win32", "启动独立桌面需要 Windows")
    require(editor.name.lower() == "unity.exe" and editor.is_file(), "需要可信 Unity.exe 路径")
    command = "(Get-Item -LiteralPath $env:QA_EDITOR_PATH).VersionInfo.ProductVersion"
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    value = subprocess.check_output([str(shell), "-NoProfile", "-NonInteractive", "-Command", command],
                                    env=dict(os.environ, QA_EDITOR_PATH=str(editor)),
                                    timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
    result = value.decode("ascii").strip().split("_")[0]
    require(re.fullmatch(VERSION, result), f"不支持的编辑器版本 {result}")
    return result


@contextmanager
def lease(workspace):
    import msvcrt
    with (workspace / MARKER).open("r+b") as stream:
        stream.seek(0, 2)
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            require(not (workspace / "Project/Temp/UnityLockfile").exists(),
                    "副本仍被打开或有残余锁，先核对所属进程")
            yield
        finally:
            stream.seek(0, 2)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def validate_png(path, width, height):
    data = path.read_bytes()
    require(data.startswith(b"\x89PNG\r\n\x1a\n"), f"截图格式错误 {path}")
    pos, kinds = 8, []
    while pos + 12 <= len(data):
        size, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + size + 8
        require(end + 4 <= len(data) and
                zlib.crc32(data[pos+4:end]) == struct.unpack_from(">I", data, end)[0], "截图损坏")
        if not kinds:
            require(kind == b"IHDR" and size == 13 and
                    struct.unpack_from(">II", data, pos+8) == (width, height), "截图分辨率错误")
        kinds.append(kind)
        pos = end + 4
    require(pos == len(data) and b"IDAT" in kinds and kinds[-1] == b"IEND", "截图不完整")
    return hashlib.sha256(data).hexdigest()


def evidence(folder, cfg):
    rows = [json.loads(line) for line in (folder / "events.jsonl").read_text(encoding="utf-8-sig").splitlines()]
    require([r["step"] for r in rows if r["message"] == "完成"] == list(range(1, len(cfg["steps"])+1)),
            "步骤回读不完整")
    expected = [(i, "状态已匹配 " + step["state"]) for i, step in enumerate(cfg["steps"], 1)
                if step["op"] == "wait"]
    actual = [(r["step"], r["message"]) for r in rows if r["message"].startswith("状态已匹配 ")]
    require(expected == actual, "状态断言回读不一致")
    maps = {}
    for i, step in enumerate(cfg["steps"], 1):
        if step["op"] != "map":
            continue
        name = f"{i:03}-{step['name']}.controls.json"
        file = folder / name
        no_link(file)
        view = load(file)
        require(view["width"] == cfg["width"] and view["height"] == cfg["height"] and
                isinstance(view["nodes"], list) and view["nodes"] and
                all(isinstance(node.get("path"), str) and node["path"] for node in view["nodes"]),
                "控件清单错误")
        maps[name] = digest(file)
    require(sorted(p.name for p in folder.glob("*.controls.json")) == list(maps), "控件清单数量错误")
    return maps


def verify(folder, cfg, pid, code):
    require((folder / "result.json").is_file(), f"缺少回执，Editor 退出码 {code}，检查 Editor.log")
    receipt = load(folder / "result.json")
    require(receipt["run"] == folder.name and receipt["pid"] == pid and
            receipt["unity"] == cfg["unity"] and receipt["desktop"] == cfg["desktop"],
            "回执身份不匹配")
    require(receipt["passed"] is True and code == 0, f"测试未完成 {receipt.get('error', '')}")
    require(receipt["completed"] == len(cfg["steps"]) and receipt["stopped"] is True,
            "操作未完成或未退出 Play")
    require(not (folder / "cancel").exists(), "收到取消请求")
    files = [f"{i:03}-{s['name']}.png" for i, s in enumerate(cfg["steps"], 1) if s["op"] == "shot"]
    require(sorted(p.name for p in folder.glob("*.png")) == files, "截图清单不一致")
    for name in files:
        no_link(folder / name)
    return {name: validate_png(folder / name, cfg["width"], cfg["height"]) for name in files}


def execute(workspace, editor, info, cfg, timeout):
    run = uuid.uuid4().hex
    folder = workspace / "runs" / run
    folder.mkdir()
    cfg.update(run=run, desktop="UnityQA_" + run, unity=info["unity"], demo=info["demo"])
    write_json(folder / "plan.json", cfg)
    report = dict(run=run, passed=False, editor=str(editor), planHash=digest(folder / "plan.json"))
    try:
        argv = [str(editor), "-projectPath", str(workspace / "Project"), "-force-d3d11",
                "-job-worker-count", "2", "-logFile", str(folder / "Editor.log"),
                "-executeMethod", "BackgroundQA.Runner.Start", "-backgroundQaRun", run]
        pid, code = run_editor(argv, folder, cfg["desktop"], timeout)
        report.update(pid=pid, exitCode=code)
        require(report["planHash"] == digest(folder / "plan.json"), "运行中计划被更改")
        images = verify(folder, cfg, pid, code)
        maps = evidence(folder, cfg)
        report.update(passed=True, images=images, maps=maps,
                      assertions=sum(s["op"] == "wait" for s in cfg["steps"]))
    except (Exception, KeyboardInterrupt) as exc:
        report["error"] = str(exc) or "操作中断"
        raise
    finally:
        write_json(folder / "summary.json", report)
    print(f"步骤完成，状态断言 {report['assertions']} 次，截图 {len(images)} 张，控件清单 {len(maps)} 份。结果 {folder}")


def main():
    cli = argparse.ArgumentParser(description="Unity 隔离桌面界面测试")
    modes = cli.add_subparsers(dest="mode", required=True)
    for name, purpose in [("demo", "创建并运行内置示例"), ("prepare", "复制项目到新目录"),
                          ("check", "只读校验工作目录和计划"), ("run", "在独立副本运行计划")]:
        cmd = modes.add_parser(name, help=purpose)
        cmd.add_argument("--workspace", type=Path, required=True, help="独立测试工作目录")
        if name == "prepare":
            cmd.add_argument("--source", type=Path, required=True, help="已核准的离线项目路径")
        if name in ("check", "run"):
            cmd.add_argument("--plan", type=Path, help="外部 JSON 步骤文件")
        if name in ("demo", "run"):
            cmd.add_argument("--editor", type=Path, required=True, help="匹配版本的 Unity.exe")
            cmd.add_argument("--timeout", type=int, default=600, help="总时限（秒），含导入")
        if name == "run":
            cmd.add_argument("--confirm-isolated", action="store_true",
                             help="已核实项目可信，正式数据、外部服务和账号已隔离")
    args = cli.parse_args()
    workspace = direct(args.workspace)
    if args.mode == "prepare":
        install(workspace, source=args.source)
        return
    if args.mode == "demo":
        install(workspace, demo_version=editor_version(args.editor.resolve()))
    info, cfg = check(workspace, getattr(args, "plan", None))
    if args.mode == "check":
        print(f"计划有效，Unity {info['unity']}，共 {len(cfg['steps'])} 步。未启动 Editor。")
        return
    require(info["demo"] or args.confirm_isolated, "请先核实项目隔离条件再使用 --confirm-isolated")
    require(15 <= args.timeout <= 7200, "总时限应为 15 到 7200 秒")
    editor = args.editor.resolve(strict=True)
    require(editor_version(editor) == info["unity"], "Editor 与工程版本不匹配")
    with lease(workspace):
        execute(workspace, editor, info, cfg, args.timeout)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, subprocess.SubprocessError,
            KeyboardInterrupt) as error:
        print(f"中止  {error or '已取消'}", file=sys.stderr)
        sys.exit(1)
