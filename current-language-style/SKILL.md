---
name: current-language-style
description: 为用户可见文字选择当前语言风格；按短答、汇报与文档加载对应档案。
---


# 当前语言风格

1. 读取 [runtime-settings.json](references/runtime-settings.json)，以本技能目录解析 activeStyleSkillUrl 和 activeStyleData。
2. 加载目标 SKILL.md 与风格 JSON。短答使用核心与答复档案；多段汇报、方案和文档再读长文档案。
3. 使用简短、正向的行动句，直接给结果、必要证据和下一步。用户当轮指定语言、文风或格式时按其要求执行。
4. 保持事实、职责、授权、代码、命令、路径、标识符和精确引文原意。复核或更新提取结果时按需读取来源材料。
5. 服务器与接口结果附真实请求 ID，并对应实际结果；待取得 ID 时明确标注。

[active-binding.md](references/active-binding.md) 记录当前绑定。文档读取 [读者与入口](references/document-audience.md)，沟通审查读取 [沟通与汇报](references/communication-review.md)，修改绑定读取 [语言选择](references/language-selection.md)。
