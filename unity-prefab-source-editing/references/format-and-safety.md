# Unity YAML 格式和安全边界

## 数据关系

一个文本 Prefab 由多个 YAML 文档块组成。每个块的头部 anchor 是本地 `fileID`：

```yaml
--- !u!1 &1158508787625206
GameObject:
```

常见关系：

- `GameObject.m_Component[].component.fileID` 指向组件文档。
- `Transform.m_GameObject.fileID` 指回所属 GameObject。
- `Transform.m_Father.fileID` 与 `Transform.m_Children[].fileID` 共同表达层级。
- `MonoBehaviour.m_Script.guid` 指向脚本 `.meta`。
- `m_CorrespondingSourceObject`、`m_PrefabInstance`、`m_PrefabAsset` 和 `m_Modification` 参与嵌套 Prefab 与 Variant 覆盖。

只改现有普通字段时，不应改动上述关系。

## 字段路径

CLI 使用点号和列表下标：

```text
m_Name
m_SizeDelta.x
m_Component[0].component.fileID
m_Modification.m_Modifications[2].propertyPath
```

`set` 要求最后一个字段已经存在，不会静默新增键或扩展列表。

## 结构修改条件

只有同时满足以下条件，才使用 `--allow-structural`：

1. 已列出新增、删除和保留的全部 YAML 文档 anchor。
2. 已核对 GameObject、Component 和 Transform 双向引用。
3. 已核对嵌套 Prefab、Prefab Variant 和对应源对象关系。
4. dry-run diff 只包含预期文档块和引用。
5. 写后 `validate` 没有重复 anchor 或缺失本地引用。
6. 项目要求的 Unity 导入、编译和入口验证仍会执行。

普通 `set` 只提供字段级写入。新增或删除完整 YAML 文档块使用已扩展并有关系回归的 `apply-structure`，不手拼 YAML 绕过检查。

## 结构清单入口

JSON 清单包含以下字段：

- `expectedSha256`：刚读取的原文件哈希；不一致时拒绝写入。
- `expectedAnchors`：原文件全部 anchor，按源文件顺序列出，使用字符串。
- `removeAnchors`：确实要删除的已有文档 anchor；不能重复或引用不存在的文档。
- `edits`：已有字段修改，每项为 `anchor`、`field`、`value`；字段路径与 `set` 相同，不能隐式创建字段。
- `addDocuments`：新增文档，每项为 `anchor`、`classId`、`className`、`fields`，可附 `extraAnchorData: "stripped"`。字段值使用 JSON 数据，不接收原始 YAML 文档片段。

新增支持 `GameObject/1`、`Transform/4`、`RectTransform/224`、`MonoBehaviour/114`、`PrefabInstance/1001`、`CanvasRenderer/222` 和 `Canvas/223`；类型编号不匹配时拒绝。引用及向量映射按 Unity 的行内格式输出。

先运行 dry-run，确认全部保留、新增、删除 anchor 及 unified diff；再对同一份清单增加写入参数：

```powershell
& $tool apply-structure "C:\Path\To\Foo.prefab" --manifest "C:\Path\To\structure.json"
& $tool apply-structure "C:\Path\To\Foo.prefab" --manifest "C:\Path\To\structure.json" --write --ack-source-edit
```

入口要求原文件无损往返，检查所有本地引用、GameObject/组件双向归属、Transform父子关系、PrefabInstance来源及 stripped对象身份。输出文件先重新解析并再次检查引用与字节往返；写入使用原文件快照、原子替换和完整字节回读，回读不一致时恢复快照。写后仍须核验外部 GUID 指向的实际资源、Unity 导入、编译和运行，源文件校验不能替代这些证据。

使用已安装 parser 环境运行 `scripts/test_unity_prefab_structure.py`；回归覆盖嵌套实例、stripped组件、新增/删除文档、双向引用、悬空引用、重复anchor、源文件变更和写入确认。

## 下游维护

```powershell
Set-Location "<实际 unity-yaml-parser 仓库目录>"
git remote -v
git fetch upstream
git status --short
```

`origin` 保存自己的修改，`upstream` 只用于获取原项目更新。合并上游前先运行：

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
```

Skill 的包装脚本通过 editable 安装使用该工作区，不需要重新打包；依赖或入口变化后重新运行安装脚本和 Skill 验收。
