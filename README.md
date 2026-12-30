# GameDevelopmentSkills

这个开源仓库维护可复用的游戏研发 AI 技能。项目通过版本管理的加载入口直接读取这份公共仓库。团队更新公共仓库与各自项目即可取得规则，不必重复复制个人技能。

## 从任务开始

[全部技能分类索引](docs/skill-index.md) · [游戏任务与实例](gameplay-design-review/references/gameplay-scenarios.md) · [UI 任务与实例](docs/ui-skill-map.md)

| 想做什么 | 从这里开始 |
| --- | --- |
| 做一个游戏或原型，加技能、改敌人、调关卡 | [玩法设计与审查](gameplay-design-review/SKILL.md) → [游戏画面验收](ui-design-workflow/references/feature-checks.md#游戏) |
| 做功能、改交互、查画面或反馈 | [UI 设计与实施](ui-design-workflow/SKILL.md) → [信息取舍与操作](design-for-users/references/ui-decisions.md) |
| 写逻辑、定位问题或做 Unity 测试 | [开发与测试](docs/skill-index.md#开发与测试) |
| 跟进任务、处理表格或查进度 | [项目协作](docs/skill-index.md#项目协作) |
| 更新、提交或跟进 PR | [版本与发布](docs/skill-index.md#版本与发布) |
| 写文档、整理技能或维护全局入口 | [表达与维护](docs/skill-index.md#表达与维护) |

## 开始使用

- [项目接入与更新](docs/team-loading.md) 说明首次克隆、共享加载和路径检查。只克隆仓库的项目还需要接入加载入口。
- [工具与依赖](docs/dependencies.md) 区分技能文件、外部软件和项目私有流程。
- [技能维护](docs/maintaining.md) 说明来源、索引校验与同步。早期整理过程见 [历史记录](docs/skill-review.md)。

## Skills

完整清单按 [游戏与体验](docs/skill-index.md#游戏与体验)、[界面与交互](docs/skill-index.md#界面与交互) 等主题归类。按任务读取正文和需要的参考，默认安装范围见 [team-skills.json](team-skills.json)。

## UI 设计与交互

做游戏时先想清玩家怎样轻松完成第一次操作，哪些简单规则能让他自己发现新用法。让画面及时交代规则、代价与结果，把策略选择留给玩家。

游戏或软件的功能、配置、修复影响可见内容、操作或反馈时，即使需求没有提 UI，也先核对项目规范和正式组件，连同交互、表现与实际结果一起验收。品牌、颜色、组件和工具配置保存在项目。

## 目录结构

每个 skill 作为独立子目录保存，目录内保留原始相对结构：

```text
<skill-name>/
  SKILL.md
  agents/
  scripts/
  references/
```

部分目录可能没有 `scripts` 或 `references`，以实际 skill 内容为准。

## 同步来源

当前内容同步自维护者使用的 Agent skills 目录。安装时使用团队所用 Agent 支持的 skills 目录，不依赖维护者的本机路径。

同步时建议整目录复制对应 skill，而不是只复制 `SKILL.md`，这样可以保留脚本、模板、参考文档和 agent 配置。

`programming-design-style` 与 `programming-design-review` 需要配套使用，安装后保持两个目录同级：写逻辑前加载设计规范并遵照实现；检查已有逻辑时使用巡检入口。
