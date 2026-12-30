# 共享技能索引

按要做的事选第一项，沿正文只读相关参考。知道名称时可直接搜索英文标识。安装范围由 [团队清单](../team-skills.json) 决定，项目接入见 [加载说明](team-loading.md)。

[游戏与体验](#游戏与体验) · [界面与交互](#界面与交互) · [开发与测试](#开发与测试) · [项目协作](#项目协作) · [版本与发布](#版本与发布) · [表达与维护](#表达与维护)

## 游戏与体验

做游戏从玩家第一次能做什么开始。关卡、敌人、成长、解谜、经营和玩法修复分别见 [游戏任务索引](../gameplay-design-review/references/gameplay-scenarios.md)。涉及画面和操作时同时进入 [UI 任务索引](ui-skill-map.md)。

| 要做的事 | 技能入口 | 重点 |
| --- | --- | --- |
| 做新游戏或原型，加技能、改敌人、调数值、评审玩法 | [gameplay-design-review](../gameplay-design-review/SKILL.md) | 第一次能上手，之后能自己发现、验证和复用策略。修复时保护玩家权益 |
| 新增功能、改配置或修复问题会改变画面、操作或反馈 | [ui-design-workflow](../ui-design-workflow/SKILL.md) | 按请求区分方案、实现与验收。即使没提 UI，也从入口查到结果，涉及多项效果时[分别检查正文和预览](../ui-design-workflow/references/feature-checks.md#分色与图标验收) |
| 规划、制作或审查游戏及功能效果图 | [gameplay-screen-effect-inventory](../gameplay-screen-effect-inventory/SKILL.md) | 按可见状态和操作安排画面、转场与可点击演示 |

## 界面与交互

| 要做的事 | 技能入口 | 重点 |
| --- | --- | --- |
| 决定信息何时出现、如何分配空间、哪些图标和数值要突出 | [design-for-users](../design-for-users/SKILL.md) | 按任务取舍信息，安排导航与提示，保留必要指引和美术。遇到拥挤或空旷时查 [内容增减与布局](../design-for-users/references/ui-decisions.md#内容增减时怎样布局) |
| 减少等待、处理连续输入、保存、同步和失败恢复 | [design-responsive-interactions](../design-responsive-interactions/SKILL.md) | 优先保持可操作，反馈真实进度与结果 |
| 在截图上标位置、对齐控件或比对实现 | [visual-annotation-effects](../visual-annotation-effects/SKILL.md) | 统一坐标、校对标注和落点 |
| 处理多帧轨迹、挂点或空间标注 | [spatial-annotation-effects](../spatial-annotation-effects/SKILL.md) | 兼容已有调用，复用视觉标注的多帧规则 |
| 设计聊天、历史、未读、消息投递或通知体验 | [design-chat-app-experience](../design-chat-app-experience/SKILL.md) | 会话身份、阅读位置、进度与恢复 |
| 做 Avalonia 桌面窗口 | [avalonia-ui-design](../avalonia-ui-design/SKILL.md) | 布局、绑定、焦点和实际窗口验证 |

## 开发与测试

| 要做的事 | 技能入口 | 重点 |
| --- | --- | --- |
| 写新逻辑、改已有实现或重构 | [programming-design-style](../programming-design-style/SKILL.md) | 先查数据归属和调用关系，改后检查关联行为 |
| 理解已有逻辑、定位故障或做代码审查 | [programming-design-review](../programming-design-review/SKILL.md) | 按证据解释原因与影响，纯审查保持只读 |
| 检查 AI 辅助实现与 Agent 执行风险 | [ai-code-security-review](../ai-code-security-review/SKILL.md) | 核对凭据保护、信任边界和发布风险 |
| 查看、比较或修改 Unity 文本 Prefab | [unity-prefab-source-editing](../unity-prefab-source-editing/SKILL.md) | 处理源文件和引用，解析工具见依赖说明 |
| 在独立桌面回归 Unity 界面 | [unity-background-qa](../unity-background-qa/SKILL.md) | Windows、Unity 2022.3 与 uGUI，使用隔离副本操作、截图和断言 |
| 执行游戏日常或周常自动化 | [run-stable-game-automation](../run-stable-game-automation/SKILL.md) | 按日志核实结果，处理接管、并发与重试 |

## 项目协作

| 要做的事 | 技能入口 | 重点 |
| --- | --- | --- |
| 推进多步任务、处理失败并验收 | [continuous-task-execution](../continuous-task-execution/SKILL.md) | 沿用任务范围，区分实施、交付和验收 |
| 读取、搜索或更新腾讯文档 | [read-tencent-docs-opendoc](../read-tencent-docs-opendoc/SKILL.md) | 查原文和定位，按授权写回并复核 |
| 从任务表整理待办、形成方案并处理已确认项 | [ai-automation-workflow](../ai-automation-workflow/SKILL.md) | 从单项调查追到回填与实施 |
| 巡检项目进度、区分待实现和待验收 | [project-progress-pm](../project-progress-pm/SKILL.md) | 维护进度表、批注和待确认队列 |

## 版本与发布

| 要做的事 | 技能入口 | 重点 |
| --- | --- | --- |
| 更新本地仓库、合并上游变化 | [github-pull-workflow](../github-pull-workflow/SKILL.md) | 保护本地修改，核对迁移和兼容性 |
| 提交并推送到 GitHub | [github-submit-workflow](../github-submit-workflow/SKILL.md) | 核对归属、脱敏、说明、验证和远端版本 |
| 提交并跟进 Pull Request | [github-pr-workflow](../github-pr-workflow/SKILL.md) | 处理评审、检查、冲突和维护者反馈 |

## 表达与维护

| 要做的事 | 技能入口 | 重点 |
| --- | --- | --- |
| 为答复、汇报或文档选择当前风格 | [current-language-style](../current-language-style/SKILL.md) | 读取当前绑定，按文体选择档案 |
| 按绑定使用简明中文 | [direct-evidence-language-style](../direct-evidence-language-style/SKILL.md) | 说清结果、证据和剩余事项 |
| 写科普、技术说明或项目介绍 | [clear-science-writing](../clear-science-writing/SKILL.md) | 面向非专业读者解释事实和依据 |
| 维护 AGENTS.md、技能或提示词 | [agent-instruction-maintenance](../agent-instruction-maintenance/SKILL.md) | 核对实际入口、规则来源、引用与读取预算 |

需要安装环境时查 [依赖说明](dependencies.md)。维护索引和验证入口见 [共享技能维护](maintaining.md)。
