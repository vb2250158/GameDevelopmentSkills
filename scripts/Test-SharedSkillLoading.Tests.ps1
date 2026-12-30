#requires -Version 7.0
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$validator = Join-Path $PSScriptRoot 'Test-SharedSkillLoading.ps1'
$source = Split-Path -Parent $PSScriptRoot
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('shared-skills-' + [Guid]::NewGuid().ToString('N'))
$project = Join-Path $fixture 'Art Project'
$shared = Join-Path $fixture 'GameDevelopmentSkills'
$savedOverride = $env:GAME_DEVELOPMENT_SKILLS_ROOT
$passed = 0
function Check([bool]$Condition, [string]$Label) {
    if (-not $Condition) { throw "FAILED: $Label" }
    $script:passed++
}
function Expect-Failure([scriptblock]$Action, [string]$Label) {
    $failed = $false
    try { & $Action | Out-Null } catch { $failed = $true }
    Check $failed $Label
}
try {
    $env:GAME_DEVELOPMENT_SKILLS_ROOT = $null
    $null = New-Item -ItemType Directory -Path "$project/.agents/skills/shared-game-development", "$project/.github", $shared -Force
    Copy-Item -LiteralPath "$source/templates/shared-skills.json" -Destination "$project/.agents/shared-skills.json"
    foreach ($entry in @('AGENTS.md', '.github/copilot-instructions.md')) {
        Set-Content -LiteralPath (Join-Path $project $entry) -Value '# Synthetic project entry' -Encoding utf8
    }
    $loader = Join-Path $project '.agents/skills/shared-game-development/SKILL.md'
    Copy-Item -LiteralPath "$source/templates/shared-game-development/SKILL.md" -Destination $loader
    Copy-Item -LiteralPath "$source/team-skills.json" -Destination "$shared/team-skills.json"
    $manifest = Get-Content -LiteralPath "$shared/team-skills.json" -Raw | ConvertFrom-Json
    Check ('ui-design-workflow' -in $manifest.core -and 'ui-design-workflow' -notin $manifest.optional) 'Feature UI route is present exactly in core'
    Check ((Get-Content -LiteralPath $loader -Raw -Encoding utf8).Contains('`ui-design-workflow`')) 'Project loader routes UI changes'
    Check ('gameplay-design-review' -in $manifest.core -and 'gameplay-design-review' -notin $manifest.optional) '玩法设计是默认入口'
    foreach ($entry in @($loader, "$source/agent-instruction-maintenance/references/global-AGENTS.md")) {
        $body = Get-Content -LiteralPath $entry -Raw -Encoding utf8
        Check ($body.Contains('`gameplay-design-review`') -and $body.Contains('`ui-design-workflow`')) "入口缺少玩法或 UI 技能 $entry"
    }
    # 索引中的每个主条目直接打开同名技能，新增、遗漏、重复或改名都要同步。
    $index = Get-Content -LiteralPath "$source/docs/skill-index.md" -Raw -Encoding utf8
    $links = [regex]::Matches($index, '\[([^\]]+)\]\(\.\./([^/]+)/SKILL\.md\)')
    $indexed = foreach ($link in $links) {
        $name = $link.Groups[2].Value
        Check ($link.Groups[1].Value -ceq $name -and (Test-Path -LiteralPath "$source/$name/SKILL.md" -PathType Leaf)) "无效的索引入口 $link"
        $name
    }
    $registered = @($manifest.core) + @($manifest.optional)
    Check ($indexed.Count -eq $registered.Count -and -not (Compare-Object $registered $indexed -CaseSensitive)) '索引应逐一对应团队清单'
    foreach ($name in @($manifest.core) + @($manifest.optional)) {
        $null = New-Item -ItemType Directory -Path "$shared/$name" -Force
        Set-Content -LiteralPath "$shared/$name/SKILL.md" -Value '# Synthetic skill' -Encoding utf8
    }
    $null = New-Item -ItemType Directory -Path "$shared/current-language-style/references", "$shared/direct-evidence-language-style/references" -Force
    Copy-Item -LiteralPath "$source/current-language-style/references/runtime-settings.json" -Destination "$shared/current-language-style/references/runtime-settings.json"
    Set-Content -LiteralPath "$shared/direct-evidence-language-style/references/style-data.json" -Value '{}' -Encoding utf8
    $first = & $validator -ProjectPath $project
    Check ($first.Repository -eq $shared -and $first.Skills -eq (@($manifest.core) + @($manifest.optional)).Count -and $first.Writes -eq 0) 'Relocated sibling checkout with spaces'
    Check (-not (Test-Path -LiteralPath "$project/.agents/skills/current-language-style")) 'No copied skill installation'
    Push-Location ([IO.Path]::GetTempPath())
    try { $otherCwd = & $validator -ProjectPath $project } finally { Pop-Location }
    Check ($otherCwd.Repository -eq $shared) 'Resolution independent of shell working directory'
    $env:GAME_DEVELOPMENT_SKILLS_ROOT = $shared
    Check ((& $validator -ProjectPath $project).Repository -eq $shared) 'Explicit repository override'
    $env:GAME_DEVELOPMENT_SKILLS_ROOT = 'relative-path'
    Expect-Failure { & $validator -ProjectPath $project } 'Reject relative environment override'
    $env:GAME_DEVELOPMENT_SKILLS_ROOT = $null
    $manifest.optional += 'new-shared-skill'
    $manifest | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath "$shared/team-skills.json" -Encoding utf8
    Expect-Failure { & $validator -ProjectPath $project } 'Reject missing skill after incomplete update'
    $null = New-Item -ItemType Directory -Path "$shared/new-shared-skill"
    Set-Content -LiteralPath "$shared/new-shared-skill/SKILL.md" -Value '# Newly pulled skill' -Encoding utf8
    Check ((& $validator -ProjectPath $project).Skills -eq ($first.Skills + 1)) 'Updated shared source visible without reinstalling project'
    $manifest.dependencies.'current-language-style' = @('unregistered-style')
    $manifest | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath "$shared/team-skills.json" -Encoding utf8
    Expect-Failure { & $validator -ProjectPath $project } 'Reject unregistered dependency'
    [pscustomobject]@{ Passed = $passed; Failed = 0; Fixture = $fixture }
} finally {
    $env:GAME_DEVELOPMENT_SKILLS_ROOT = $savedOverride
}
