#requires -Version 7.0
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot 'Install-TeamSkills.ps1'
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('game-skills-test-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory((Join-Path $fixture 'Assets'))
[void][IO.Directory]::CreateDirectory((Join-Path $fixture 'ProjectSettings'))
$checks = 0
function Assert-True([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
    $script:checks++
}
$preview = & $installer -ProjectPath $fixture | ConvertFrom-Json
Assert-True (-not $preview.Applied -and -not (Test-Path -LiteralPath (Join-Path $fixture '.agents'))) 'Preview wrote files.'
$first = & $installer -ProjectPath $fixture -Apply | ConvertFrom-Json
$uiRequired = @('ui-design-workflow', 'design-for-users', 'design-responsive-interactions', 'gameplay-screen-effect-inventory', 'visual-annotation-effects', 'spatial-annotation-effects', 'design-chat-app-experience', 'avalonia-ui-design')
$expected = @('current-language-style', 'direct-evidence-language-style', 'continuous-task-execution', 'programming-design-style', 'programming-design-review', 'gameplay-design-review') + $uiRequired
Assert-True ($first.Applied -and $first.AddedOrPlanned -gt 0 -and -not (Compare-Object $expected $first.Skills)) 'Core installation with design dependencies failed.'
$installed = Join-Path $fixture '.agents/skills'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
foreach ($name in $first.Skills) {
    # Get-Content 会跳过 BOM。技能加载器要求首行分隔符从文件第一个字节开始。
    $body = $utf8.GetString([IO.File]::ReadAllBytes("$installed/$name/SKILL.md"))
    Assert-True ($body -match '\A---\r?\n([\s\S]+?)\r?\n---(?:\r?\n|$)') "Invalid frontmatter at byte zero: $name"
    $header = $Matches[1]
    Assert-True ($header -match "(?m)^name: $([regex]::Escape($name))\s*$") "Installed skill name mismatch: $name"
}
foreach ($name in $uiRequired + @('gameplay-design-review')) {
    $metadata = Get-Content -LiteralPath "$installed/$name/agents/openai.yaml" -Raw -Encoding utf8
    Assert-True ($metadata.Contains('$' + $name)) "Missing invocation in UI metadata: $name"
}
foreach ($name in @('programming-design-style', 'programming-design-review', 'gameplay-design-review')) {
    $body = Get-Content -LiteralPath "$installed/$name/SKILL.md" -Raw -Encoding utf8
    Assert-True ($body.Contains('(../ui-design-workflow/SKILL.md)')) "Missing route from $name to UI workflow"
}
foreach ($name in @('programming-design-style', 'programming-design-review', 'ui-design-workflow', 'gameplay-screen-effect-inventory')) {
    $body = Get-Content -LiteralPath "$installed/$name/SKILL.md" -Raw -Encoding utf8
    Assert-True ($body.Contains('(../gameplay-design-review/SKILL.md)')) "未接入玩法设计 $name"
}
foreach ($path in @('design-for-users/references/ui-decisions.md', 'ui-design-workflow/references/feature-checks.md', 'design-chat-app-experience/references/progress.md', 'gameplay-design-review/references/gameplay-scenarios.md')) {
    $sourceFile = Join-Path (Split-Path -Parent $PSScriptRoot) $path
    Assert-True ((Get-FileHash -LiteralPath "$installed/$path").Hash -eq (Get-FileHash -LiteralPath $sourceFile).Hash) "UI reference missing or different: $path"
}
$gameplayDependency = Join-Path $fixture '.agents/skills/gameplay-design-review/SKILL.md'
Assert-True (Test-Path -LiteralPath $gameplayDependency -PathType Leaf) 'Gameplay design review dependency was not installed.'
$designDependency = Join-Path $fixture '.agents/skills/design-responsive-interactions/SKILL.md'
Assert-True (Test-Path -LiteralPath $designDependency -PathType Leaf) 'Responsive interaction design dependency was not installed.'
$again = & $installer -ProjectPath $fixture -Apply | ConvertFrom-Json
Assert-True ($again.AddedOrPlanned -eq 0 -and $again.Unchanged -eq $first.AddedOrPlanned) 'Repeated installation was not idempotent.'
$explicitGame = & $installer -ProjectPath $fixture -Include gameplay-design-review -Apply | ConvertFrom-Json
Assert-True ($explicitGame.AddedOrPlanned -eq 0 -and -not (Compare-Object $first.Skills $explicitGame.Skills)) '显式选择玩法技能应复用默认安装'
$bindingRoot = Join-Path $fixture '.agents/skills/current-language-style'
$binding = Get-Content -LiteralPath (Join-Path $bindingRoot 'references/runtime-settings.json') -Raw | ConvertFrom-Json
Assert-True (Test-Path -LiteralPath (Join-Path $bindingRoot ($binding.activeStyleSkillUrl + '/SKILL.md'))) 'Style skill binding cannot resolve.'
Assert-True (Test-Path -LiteralPath (Join-Path $bindingRoot $binding.activeStyleData)) 'Style data binding cannot resolve.'
$qa = & $installer -ProjectPath $fixture -Include unity-background-qa -Apply | ConvertFrom-Json
$qaRoot = Join-Path $fixture '.agents/skills/unity-background-qa'
Assert-True ('unity-background-qa' -in $qa.Skills -and $qa.AddedOrPlanned -gt 0) 'Optional Unity QA installation failed.'
foreach ($item in @('scripts/unity_qa.py', 'assets/Editor/Runner.cs.txt', 'assets/Runtime/QaInput.cs.txt', 'assets/demo.json', 'references/plan.md')) {
    Assert-True (Test-Path -LiteralPath (Join-Path $qaRoot $item) -PathType Leaf) "Unity QA file missing: $item"
}
$qaAgain = & $installer -ProjectPath $fixture -Include unity-background-qa -Apply | ConvertFrom-Json
Assert-True ($qaAgain.AddedOrPlanned -eq 0) 'Repeated Unity QA installation wrote files.'
$optional = & $installer -ProjectPath $fixture -Include project-progress-pm -Apply | ConvertFrom-Json
Assert-True ('ai-automation-workflow' -in $optional.Skills -and 'read-tencent-docs-opendoc' -in $optional.Skills) 'Optional dependencies were omitted.'
$ui = & $installer -ProjectPath $fixture -Include ui-design-workflow -Apply | ConvertFrom-Json
Assert-True ($ui.AddedOrPlanned -eq 0) 'Explicit UI request should reuse the default installation.'
Assert-True (@($uiRequired | Where-Object { $_ -notin $ui.Skills }).Count -eq 0) 'UI workflow dependencies were omitted.'
Assert-True (Test-Path -LiteralPath (Join-Path $fixture '.agents/skills/visual-annotation-effects/references/motion-annotation.md') -PathType Leaf) 'Spatial route lost its shared reference.'
$uiAgain = & $installer -ProjectPath $fixture -Include ui-design-workflow -Apply | ConvertFrom-Json
Assert-True ($uiAgain.AddedOrPlanned -eq 0) 'Repeated UI installation was not idempotent.'
$target = Join-Path $fixture '.agents/skills/continuous-task-execution/SKILL.md'
[IO.File]::AppendAllText($target, "`nLocal custom rule.`n")
$hash = (Get-FileHash -LiteralPath $target).Hash
$rejected = $false
try { & $installer -ProjectPath $fixture -Include unity-prefab-source-editing -Apply | Out-Null } catch { $rejected = $_.Exception.Message -match 'Existing files differ' }
Assert-True ($rejected -and (Get-FileHash -LiteralPath $target).Hash -eq $hash -and -not (Test-Path -LiteralPath (Join-Path $fixture '.agents/skills/unity-prefab-source-editing'))) 'Conflict did not reject the whole batch or changed local content.'
$rejected = $false
try { & $installer -ProjectPath $fixture -Include '../outside' -Apply | Out-Null } catch { $rejected = $_.Exception.Message -match 'Unknown skill' }
Assert-True $rejected 'Traversal in a skill name was accepted.'
$rejected = $false
try { & $installer -ProjectPath (Join-Path $fixture 'Assets') -Apply | Out-Null } catch { $rejected = $_.Exception.Message -match 'not a Unity project' }
Assert-True $rejected 'Non-project target was accepted.'
$obstruction = Join-Path $fixture 'obstruction'
[void][IO.Directory]::CreateDirectory((Join-Path $obstruction 'Assets'))
[void][IO.Directory]::CreateDirectory((Join-Path $obstruction 'ProjectSettings'))
[IO.File]::WriteAllText((Join-Path $obstruction '.agents'), 'keep')
$rejected = $false
try { & $installer -ProjectPath $obstruction -Apply | Out-Null } catch { $rejected = $_.Exception.Message -match 'obstructed' }
Assert-True ($rejected -and [IO.File]::ReadAllText((Join-Path $obstruction '.agents')) -eq 'keep') 'Obstruction was not preserved.'
[pscustomobject]@{Passed=$checks; Failed=0; Fixture=$fixture} | ConvertTo-Json
