$ErrorActionPreference = "Stop"

function Now-Iso {
    (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")
}

function Ensure-Dir([string]$Path) {
    if (-not (Test-Path $Path)) {
        New-Item -ItemType Directory -Force -Path $Path | Out-Null
    }
}

function Read-TextIfExists([string]$Path) {
    if (Test-Path $Path) {
        return Get-Content -Raw -Encoding UTF8 $Path
    }
    return $null
}

function Try-ParseJson([string]$Path) {
    try {
        $raw = Read-TextIfExists $Path
        if (-not $raw) {
            return $null
        }
        return $raw | ConvertFrom-Json
    } catch {
        return $null
    }
}

function Contains-Regex([string]$Text, [string]$Pattern) {
    if (-not $Text) {
        return $false
    }
    return [bool]([regex]::IsMatch($Text, $Pattern, [Text.RegularExpressions.RegexOptions]::Multiline))
}

function Detect-VenvPython([string]$RepoRoot) {
    $candidates = @(".venv", "venv", ".python-venv")
    foreach ($candidate in $candidates) {
        $venvPath = Join-Path $RepoRoot $candidate
        if (Test-Path $venvPath) {
            $pythonPath = Join-Path $venvPath "Scripts\python.exe"
            if (Test-Path $pythonPath) {
                return @{
                    Venv = $venvPath
                    Python = $pythonPath
                }
            }
        }
    }
    return @{
        Venv = $null
        Python = "python"
    }
}

function Detect-RepoKind([bool]$HasPyproject, [bool]$HasPackageJson) {
    if ($HasPyproject -and $HasPackageJson) {
        return "mixed"
    }
    if ($HasPyproject) {
        return "python"
    }
    if ($HasPackageJson) {
        return "node"
    }
    return "docs-only"
}

function Pick-NodeScript($Scripts, [string[]]$Candidates) {
    foreach ($candidate in $Candidates) {
        if ($Scripts.ContainsKey($candidate)) {
            return $candidate
        }
    }
    return $null
}

function Get-VisibleDirectories([string]$Path) {
    $exclude = @(
        ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache",
        "node_modules", "dist", "build", ".next", ".turbo", ".cache", ".idea", ".vscode"
    )

    if (-not (Test-Path $Path)) {
        return @()
    }

    return Get-ChildItem -Path $Path -Force -Directory |
        Where-Object { $exclude -notcontains $_.Name } |
        Sort-Object Name
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$docsDir = Join-Path $repoRoot "docs"
$scriptsDir = Join-Path $repoRoot "scripts"
$tasksDir = Join-Path $repoRoot "tasks"
$archiveDir = Join-Path $tasksDir "archive"

foreach ($dir in @($docsDir, $scriptsDir, $tasksDir, $archiveDir)) {
    Ensure-Dir $dir
}

$repoMapPath = Join-Path $docsDir "repo_map.md"
$verifyProfilePath = Join-Path $docsDir "verify_profile.md"
$todoPath = Join-Path $tasksDir "todo.md"
$donePath = Join-Path $tasksDir "done.md"
$lessonsPath = Join-Path $tasksDir "lessons.md"

if (-not (Test-Path $todoPath)) {
    Set-Content -Path $todoPath -Encoding utf8 -Value @'
# Todo

## Active

- No active items right now.
'@
}

if (-not (Test-Path $donePath)) {
    Set-Content -Path $donePath -Encoding utf8 -Value @'
# Done

## Completed Work Ledger
'@
}

if (-not (Test-Path $lessonsPath)) {
    Set-Content -Path $lessonsPath -Encoding utf8 -Value @'
# Lessons

## Reusable Lessons
'@
}

$timestamp = Now-Iso
$pyprojectPath = Join-Path $repoRoot "pyproject.toml"
$packageJsonPath = Join-Path $repoRoot "package.json"
$testsDir = Join-Path $repoRoot "tests"
$demoScriptPaths = @(
    (Join-Path $repoRoot "scripts\demo_minimal_chain.py"),
    (Join-Path $repoRoot "scripts\demo_websocket_chain.py")
)

$hasPyproject = Test-Path $pyprojectPath
$hasPackageJson = Test-Path $packageJsonPath
$hasTestsDir = Test-Path $testsDir
$existingDemoScripts = @($demoScriptPaths | Where-Object { Test-Path $_ })
$pyprojectText = Read-TextIfExists $pyprojectPath
$packageJson = Try-ParseJson $packageJsonPath

$repoKind = Detect-RepoKind -HasPyproject $hasPyproject -HasPackageJson $hasPackageJson
$venvInfo = Detect-VenvPython $repoRoot
$pythonCmd = $venvInfo.Python
$venvPath = $venvInfo.Venv

$pyHasPytestConfig = Contains-Regex $pyprojectText '^\[tool\.pytest\.ini_options\]'
$pyMentionsPytest = Contains-Regex $pyprojectText '(?m)^\s*"pytest([<=>].*)?"\s*,?\s*$'
$pyHasRuffConfig = Contains-Regex $pyprojectText '^\[tool\.ruff\]'
$pyMentionsRuff = Contains-Regex $pyprojectText '(?m)^\s*"ruff([<=>].*)?"\s*,?\s*$'
$pyHasMypyConfig = Contains-Regex $pyprojectText '^\[tool\.mypy\]'
$pyMentionsMypy = Contains-Regex $pyprojectText '(?m)^\s*"mypy([<=>].*)?"\s*,?\s*$'
$pyUsesHatchling = (Contains-Regex $pyprojectText '^\[build-system\]') -and (Contains-Regex $pyprojectText '(?m)hatchling')
$pyMentionsUv = Contains-Regex $pyprojectText '^\[tool\.uv\]'
$pyMentionsPoetry = Contains-Regex $pyprojectText '^\[tool\.poetry\]'

$nodeScripts = @{}
if ($packageJson -and $packageJson.scripts) {
    $packageJson.scripts.PSObject.Properties | ForEach-Object {
        $nodeScripts[$_.Name] = [string]$_.Value
    }
}

$nodeLint = Pick-NodeScript $nodeScripts @("lint")
$nodeTypecheck = Pick-NodeScript $nodeScripts @("typecheck", "check", "tsc")
$nodeTest = Pick-NodeScript $nodeScripts @("test", "unit", "ci:test")
$nodeBuild = Pick-NodeScript $nodeScripts @("build")

$verify = New-Object System.Collections.Generic.List[string]
$verify.Add("# Verify Profile")
$verify.Add("")
$verify.Add('> Auto-generated by `scripts/refresh_agent_context.ps1`')
$verify.Add("> Generated at: $timestamp")
$verify.Add("> Repo root: $repoRoot")
$verify.Add("> Repo kind: $repoKind")
$verify.Add("")
$verify.Add("## Current Stage")
$verify.Add("")

if ($repoKind -eq "docs-only") {
    $verify.Add("This repository is currently in a documentation and planning baseline stage.")
    $verify.Add("")
    $verify.Add("There is no verified application runtime, build chain, lint chain, or automated test suite defined in the repository yet.")
    $verify.Add("Do not invent verification commands.")
    $verify.Add("")
    $verify.Add("## Verification Order")
    $verify.Add("")
    $verify.Add("Run verification in the following order for the current stage.")
    $verify.Add("")
    $verify.Add("### 1. Refresh Context")
    $verify.Add("")
    $verify.Add('```powershell')
    $verify.Add("pwsh scripts/refresh_agent_context.ps1")
    $verify.Add('```')
    $verify.Add("")
    $verify.Add("### 2. Check Required Paths")
    $verify.Add("")
    $verify.Add('```powershell')
    $verify.Add("Get-ChildItem docs, scripts, tasks")
    $verify.Add('```')
    $verify.Add("")
    $verify.Add("### 3. Check Required Files")
    $verify.Add("")
    $verify.Add('```powershell')
    $verify.Add("Get-ChildItem docs\generic-claw-channel-adapter-plan.md, docs\repo_map.md, docs\verify_profile.md, scripts\refresh_agent_context.ps1, tasks\todo.md, tasks\done.md, tasks\lessons.md")
    $verify.Add('```')
    $verify.Add("")
    $verify.Add("### 4. Check AGENTS References")
    $verify.Add("")
    $verify.Add('```powershell')
    $verify.Add("Select-String -Path AGENTS.md -Pattern 'scripts/refresh_agent_context.ps1|docs/repo_map.md|docs/verify_profile.md|tasks/todo.md|tasks/done.md|tasks/lessons.md'")
    $verify.Add('```')
    $verify.Add("")
    $verify.Add("### 5. Check For Stale External Example Paths")
    $verify.Add("")
    $verify.Add('```powershell')
    $verify.Add("Select-String -Path AGENTS.md -Pattern 'nano-claw-public|zen_claw'")
    $verify.Add('```')
    $verify.Add("")
    $verify.Add("Note:")
    $verify.Add("")
    $verify.Add('- references to `zen-claw` or `OpenClaw` inside planning documents are allowed because they are part of the project plan, not repository path assumptions')
} else {
    $verify.Add("This repository has detectable code tooling. Use only commands inferred from repository manifests and config.")
    $verify.Add("")
    $verify.Add("## Python")
    $verify.Add("")
    $verify.Add("- pyproject.toml: $(if ($hasPyproject) { "FOUND" } else { "NOT FOUND" })")
    $verify.Add("- venv detected: $(if ($venvPath) { $venvPath } else { "NOT FOUND" })")
    $verify.Add('- python command: $python = "' + $pythonCmd + '"')
    $verify.Add("")
    $verify.Add("### Python verification commands (run in order)")
    $verify.Add("")

    if ($hasPyproject) {
        if ($pyHasRuffConfig -or $pyMentionsRuff) {
            $verify.Add("#### 1) Lint (Ruff)")
            $verify.Add('```powershell')
            $verify.Add("$pythonCmd -m ruff check .")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 1) Lint")
            $verify.Add('- Ruff not detected from `pyproject.toml`.')
            $verify.Add("")
        }

        if ($pyHasMypyConfig -or $pyMentionsMypy) {
            $verify.Add("#### 2) Typecheck (mypy)")
            $verify.Add('```powershell')
            $verify.Add("$pythonCmd -m mypy .")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 2) Typecheck")
            $verify.Add('- mypy not detected from `pyproject.toml`.')
            $verify.Add("")
        }

        if ($pyHasPytestConfig -or $pyMentionsPytest) {
            $verify.Add("#### 3) Tests (pytest)")
            $verify.Add('```powershell')
            $verify.Add("$pythonCmd -m pytest -q")
            $verify.Add('```')
            $verify.Add("")
        } elseif ($hasTestsDir) {
            $verify.Add("#### 3) Tests (unittest)")
            $verify.Add('```powershell')
            $verify.Add("$pythonCmd -m unittest discover -s tests -v")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 3) Tests")
            $verify.Add('- No pytest config or `tests/` directory detected.')
            $verify.Add("")
        }

        if ($pyUsesHatchling) {
            $verify.Add("#### 4) Build (optional)")
            $verify.Add('```powershell')
            $verify.Add("$pythonCmd -m pip install -U build")
            $verify.Add("$pythonCmd -m build")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 4) Build")
            $verify.Add("- No build command inferred from Python packaging metadata.")
            $verify.Add("")
        }

        if ($existingDemoScripts.Count -gt 0) {
            $step = 5
            foreach ($demoScript in $existingDemoScripts) {
                $relativePath = Resolve-Path -Relative $demoScript
                $modulePath = $relativePath -replace '^[.\\]+', '' -replace '\\', '.' -replace '\.py$', ''
                $verify.Add("#### $step) Demo Smoke Test")
                $verify.Add('```powershell')
                $verify.Add("$pythonCmd -m $modulePath")
                $verify.Add('```')
                $verify.Add("")
                $step += 1
            }
        }

        $verify.Add("### Installing Python dev dependencies (reference)")
        $verify.Add("")
        $verify.Add('- pip: `pip install -e .[dev]`')
        if ($pyMentionsUv) {
            $verify.Add('- uv: `uv sync --extra dev`')
        }
        if ($pyMentionsPoetry) {
            $verify.Add('- poetry: `poetry install --with dev`')
        }
        if ($pyUsesHatchling) {
            $verify.Add('- hatch: `hatch env create`')
        }
        $verify.Add("")
    }

    $verify.Add("## Node.js")
    $verify.Add("")
    $verify.Add("- package.json: $(if ($hasPackageJson) { "FOUND" } else { "NOT FOUND" })")
    $verify.Add("")
    $verify.Add("### Node verification commands (run in order)")
    $verify.Add("")

    if ($hasPackageJson -and $packageJson) {
        if ($nodeLint) {
            $verify.Add("#### 1) Lint")
            $verify.Add('```powershell')
            $verify.Add("npm run $nodeLint")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 1) Lint")
            $verify.Add('- No lint script detected in `package.json`.')
            $verify.Add("")
        }

        if ($nodeTypecheck) {
            $verify.Add("#### 2) Typecheck")
            $verify.Add('```powershell')
            $verify.Add("npm run $nodeTypecheck")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 2) Typecheck")
            $verify.Add('- No typecheck script detected in `package.json`.')
            $verify.Add("")
        }

        if ($nodeTest) {
            $verify.Add("#### 3) Tests")
            $verify.Add('```powershell')
            $verify.Add("npm run $nodeTest")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 3) Tests")
            $verify.Add('- No test script detected in `package.json`.')
            $verify.Add("")
        }

        if ($nodeBuild) {
            $verify.Add("#### 4) Build")
            $verify.Add('```powershell')
            $verify.Add("npm run $nodeBuild")
            $verify.Add('```')
            $verify.Add("")
        } else {
            $verify.Add("#### 4) Build")
            $verify.Add('- No build script detected in `package.json`.')
            $verify.Add("")
        }
    } else {
        $verify.Add("> No package.json detected; Node verification section may not apply.")
        $verify.Add("")
    }
}

$verify.Add("## Notes")
$verify.Add("")
$verify.Add("- This file is intentionally conservative and only lists commands that can be inferred from repository files.")
$verify.Add('- If tools, manifests, or repo structure change, rerun `pwsh scripts/refresh_agent_context.ps1`.')
$verify.Add("- When executable code lands in this repository, replace document-only verification with real lint/test/build/typecheck steps in this file.")
$verify.Add("")

Set-Content -Path $verifyProfilePath -Value ($verify -join "`n") -Encoding UTF8

$repoMap = New-Object System.Collections.Generic.List[string]
$repoMap.Add("# Repo Map")
$repoMap.Add("")
$repoMap.Add('> Auto-generated by `scripts/refresh_agent_context.ps1`')
$repoMap.Add("> Generated at: $timestamp")
$repoMap.Add("> Repo kind: $repoKind")
$repoMap.Add("")
$repoMap.Add("## Repository Role")
$repoMap.Add("")
$repoMap.Add("This repository is the planning and future implementation workspace for the generic claw channel adapter initiative.")
$repoMap.Add("")
$repoMap.Add("At the current stage, it is a documentation-first repository with a lightweight governance baseline.")
$repoMap.Add("")
$repoMap.Add("## Top-Level Directories (2-level view)")
$repoMap.Add("")
$repoMap.Add('```text')

$topDirs = Get-VisibleDirectories $repoRoot
foreach ($dir in $topDirs) {
    $repoMap.Add("$($dir.Name)/")
    $subDirs = Get-VisibleDirectories $dir.FullName
    foreach ($subDir in $subDirs) {
        $repoMap.Add("  $($subDir.Name)/")
    }
}

$repoMap.Add('```')
$repoMap.Add("")
$repoMap.Add("## Current Directory Responsibilities")
$repoMap.Add("")
$repoMap.Add('- `AGENTS.md`: repository-specific Codex and CLI collaboration rules')
$repoMap.Add('- `docs/`: project plans, repository map, verification profile, and future design docs')
$repoMap.Add('- `scripts/`: refresh and helper scripts used to keep repository context current')
$repoMap.Add('- `tasks/`: active work, completed work, lessons, and archived task history')
$repoMap.Add("")
$repoMap.Add("## Expected Near-Term Additions")
$repoMap.Add("")
$repoMap.Add('- `protocol/`: protocol schemas and message contract artifacts')
$repoMap.Add('- `sdk/`: host SDKs, initially expected to include Python')
$repoMap.Add('- `connectors/`: standalone connector runtimes such as Weixin')
$repoMap.Add('- `hosts/`: host-specific adapters or reference integrations')
$repoMap.Add("")
$repoMap.Add("## Update Rules")
$repoMap.Add("")
$repoMap.Add("- Update this file whenever top-level directories or ownership boundaries change.")
$repoMap.Add("- If code and documentation diverge, treat repository reality as source-of-truth and reconcile this file immediately.")
$repoMap.Add("")

Set-Content -Path $repoMapPath -Value ($repoMap -join "`n") -Encoding UTF8

Write-Output "Repository context refreshed."
Write-Output "Generated files:"
Write-Output "- docs/repo_map.md"
Write-Output "- docs/verify_profile.md"
