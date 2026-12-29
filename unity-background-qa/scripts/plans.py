"""Validate a closed QA instruction set before starting Unity."""
import json
import re
from pathlib import Path

DEMO = "Assets/BackgroundQADemo.unity"
KEYS = {"Tab": 9, "Return": 13, "Escape": 27, "Space": 32,
        "LeftArrow": 37, "UpArrow": 38, "RightArrow": 39, "DownArrow": 40}


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"JSON 字段重复 {name}")
        result[name] = value
    return result


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def integer(n, low, high):
    return type(n) is int and low <= n <= high


def safe_path(value):
    return (isinstance(value, str) and 0 < len(value) <= 512
            and not re.search(r'[\\:*?"<>|\x00-\x1f]', value)
            and all(s and s == s.strip() and not s.endswith(".") for s in value.split("/")))


def plan(path, project, demo):
    data = load(path)
    require(type(data) is dict and set(data) == {"scene", "width", "height", "steps"},
            "计划仅支持 scene、width、height、steps")
    scene, w, h, steps = (data[k] for k in ("scene", "width", "height", "steps"))
    require(safe_path(scene) and scene.startswith("Assets/") and ".." not in scene and scene.endswith(".unity"),
            "需要 Assets 下的场景相对路径")
    if demo:
        require(scene == DEMO, "样例仅允许内置场景")
    else:
        target = (project / scene).resolve(strict=True)
        require(target.is_relative_to(project / "Assets") and target.is_file(), "场景越界")
    require(integer(w, 320, 4096) and integer(h, 240, 4096) and w*h <= 8847360, "分辨率超限")
    require(type(steps) is list and 1 <= len(steps) <= 500, "需要 1 至 500 个步骤")
    compiled, outputs = [], set()
    held = None
    for index, step in enumerate(steps, 1):
        try:
            require(type(step) is dict and isinstance(step.get("op"), str), "缺少 op")
            op = step["op"]
            allowed = {"op"}
            item = dict(step)
            if op in ("wait", "move", "click", "down", "up", "wheel"):
                allowed.add("target")
                require(safe_path(step.get("target")), "需要唯一的完整层级路径 target")
            if op == "wait":
                allowed.update(("state", "timeout", "text"))
                state = step.get("state", "active")
                require(state in ("active", "inactive", "text", "enabled"), "不支持的 state")
                require(integer(step.get("timeout", 10), 1, 180), "timeout 取值 1 到 180 秒")
                require(("text" not in step and state != "text") or
                        (state == "text" and isinstance(step.get("text"), str)), "text 必须与状态匹配")
                item.update(state=state, timeout=step.get("timeout", 10))
            elif op in ("move", "click", "down", "up", "wheel"):
                allowed.update(("x", "y"))
                if "x" in step or "y" in step:
                    require(integer(step.get("x"), 0, w-1) and integer(step.get("y"), 0, h-1),
                            "x 和 y 需要同时提供且在画面内")
                    item["absolute"] = True
                if op == "wheel":
                    allowed.add("ticks")
                    require(integer(step.get("ticks"), -10, 10) and step["ticks"] != 0, "滚轮格数无效")
                if op in ("click", "down", "up"):
                    allowed.add("button")
                    button = step.get("button", "left")
                    require(button in ("left", "right"), "仅支持 left、right")
                    item["button"] = button
                    if op == "up":
                        require(held == button, "没有对应的按下")
                        held = None
                    else:
                        require(held is None, "上一个按键尚未释放")
                        if op == "down":
                            held = button
            elif op == "key":
                allowed.add("key")
                key = step.get("key")
                require(isinstance(key, str) and (key in KEYS or re.fullmatch("[A-Z0-9]", key)),
                        "请使用大写字母、数字、方向键、Tab、Return、Escape 或 Space")
                item["vk"] = KEYS[key] if key in KEYS else ord(key)
            elif op == "pause":
                allowed.add("ms")
                require(integer(step.get("ms"), 1, 60000), "ms 取值 1 到 60000")
            elif op in ("shot", "map"):
                allowed.add("name")
                name = step.get("name")
                require(isinstance(name, str) and re.fullmatch("[a-zA-Z0-9_-]{1,48}", name)
                        and name.lower() not in outputs, "输出名无效或重复")
                outputs.add(name.lower())
            else:
                raise ValueError(f"不支持操作 {op}")
            require(set(step) <= allowed, f"未知字段 {sorted(set(step)-allowed)}")
            compiled.append(item)
        except ValueError as exc:
            raise ValueError(f"步骤 {index} {exc}") from exc
    require(held is None, "计划结束前必须释放按钮")
    require(outputs or any(s["op"] == "wait" for s in compiled), "计划至少需要控件清单、截图或状态断言")
    return dict(data, steps=compiled)
