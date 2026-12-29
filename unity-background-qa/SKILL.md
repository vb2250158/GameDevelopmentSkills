---
name: unity-background-qa
description: "在 Windows 上为 Unity 2022.3 的 uGUI 界面做后台回归、按键和鼠标交互、控件定位、分辨率检查与截图。用户希望避免占用键鼠、无需桌面控制，或希望在隔离工程中复用 JSON 测试步骤时使用。适用于 Editor Play 模式的旧版 Input Manager 或 Both。"
---

# Unity 后台界面测试

对能覆盖的界面任务，优先在独立 Windows 桌面和工程副本里运行。启动器只给自己创建的 Editor 窗口投递定向消息，不移动系统光标、不切换用户桌面，不需要 Computer Use。条件不满足时报告缺口，保留可做的静态检查，不自动改用前台键鼠。

## 先确定能否运行

- 先读当前项目规则和测试授权。用户只要求分析、暂停实测或指定现有测试通道时，保持该范围。核对目标路径、在用的 Editor、机器资源和测试窗口，不接管已打开的工程。
- 使用 Windows 交互会话、64 位 Python 3.10 或更新版本（仅标准库）、已获许可且与 `ProjectVersion.txt` 完全一致的 Unity 2022.3 正式版。需要 D3D11、uGUI、Image Conversion 模块和可用的包依赖。首次导入可能下载包并占用较多磁盘、CPU、GPU。使用 Unity Hub 安装匹配的编辑器，使用 Python 官方 Windows 安装包或已有解释器。
- 鼠标与按键步骤需要工作中的 `EventSystem` 和 `StandaloneInputModule`，并保留旧输入功能。遇到仅新输入系统、UI Toolkit、自定义输入模块、原生弹窗、手柄或成品 Player，单独说明未覆盖的行为。不得为通过测试而修改原项目输入模式。
- **独立桌面只隔离窗口和输入。** 打开项目就可能执行导入器和编辑器初始化代码。先核实可信来源、存档与偏好设置、绝对路径、云同步、账号及外部 SDK 已隔离。工具会在副本进入 Play 前换用本轮独立的公司名和产品名，不能隔离所有业务写入。无法证明时只做 `prepare` 和 `check` 范围内已获授权的工作。
- 从本技能目录执行命令。项目、工作目录、计划和运行证据都放在技能之外。首次使用先跑内置小样。下方变量 `$editor`、`$source` 和 `$plan` 来自实际检查，不猜测机器路径。

## 一条命令验证本机

```powershell
$cli = Join-Path $PWD 'scripts\unity_qa.py'
$demo = Join-Path $env:TEMP ('unity-qa-demo-' + [guid]::NewGuid().ToString('N'))
python -B -X utf8 $cli demo --workspace $demo --editor $editor
```

内置[示例计划](assets/demo.json)从空工程创建面板，检查左键、右键、滚轮、空格和拖动，保留操作前后两张图。用 `run --workspace $demo --editor $editor` 可在同一示例副本重跑。离线自检执行 `python -B -X utf8 .\scripts\test_unity_qa.py`，不启动 Unity。

## 接入另一个项目

1. 选取静止、可复现且获准复制的离线源。使用源工程和所有 Unity 工程之外的全新短路径。`prepare` 仅复制 `Assets`、`Packages`、`ProjectSettings`，跳过版本库内部目录，再把测试脚本写入副本的 `Assets/UnityBackgroundQA`。不复制 Library，不在源工程安装插件。拒绝联接、外部 `file:` 依赖和同名工具目录。复制中断的目录留作检查，重新准备时换新目录。
2. 按[计划格式与诊断](references/plan.md)编写外部 JSON。先用 `map` 和 `shot` 找控件，再根据[另一界面的示例](assets/example.json)替换场景、控件路径与预期。可在同一副本换计划，源码、包或工具模板变化时重建副本。
3. 逐条检查命令退出码。`check` 只验证副本和计划，不能确认实际控件存在。核实隔离后才使用 `--confirm-isolated`。

```powershell
$cli = Join-Path $PWD 'scripts\unity_qa.py'
$work = Join-Path $env:TEMP ('unity-qa-' + [guid]::NewGuid().ToString('N'))
python -B -X utf8 $cli prepare --source $source --workspace $work
if ($LASTEXITCODE -ne 0) { throw '创建副本失败' }
python -B -X utf8 $cli check --workspace $work --plan $plan
if ($LASTEXITCODE -ne 0) { throw '计划未通过' }
```

```powershell
python -B -X utf8 $cli run --workspace $work --editor $editor --plan $plan --confirm-isolated
```

## 验收与停止

- 回读本轮 `runs/<编号>/summary.json`、`result.json`、`events.jsonl` 和实际 PNG。区分动作送达、业务状态匹配和人工看图。只有进程正常退出、两份回执通过、预期步骤与证据一致才可报步骤完成。缺少操作后的状态断言，只能报告动作或截图结果。
- 报告具体版本、分辨率、目标操作、前后状态、失败步骤、证据路径与未覆盖项。该工具测试 Editor 内的 uGUI。不能据此宣布真机、系统级键鼠、平台服务或性能验收通过。
- `Ctrl+C` 或在**本轮**运行目录新建空文件 `cancel` 即可取消。启动器先等正常退出，必要时只结束自己创建的进程。保留现场，不清其他进程、锁或账号，不修改防火墙。日志和截图可能涉及项目数据，仅在获准范围内保存和分享。
