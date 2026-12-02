# J01 setup. Run from a Conda-enabled PowerShell session.
$ErrorActionPreference = 'Stop'
$EnvName = 'adas-trustguard-py311'
$Root = Split-Path -Parent $PSScriptRoot
function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command failed (exit $LASTEXITCODE)." }
}
Push-Location $Root
try {
    Write-Host '[1/6] Checking prerequisites'
    Get-Command conda -ErrorAction Stop | Out-Null
    Get-Command git -ErrorAction Stop | Out-Null
    Invoke-Checked 'conda' @('--version')
    Invoke-Checked 'git' @('--version')
    Write-Host '[2/6] Creating or verifying Conda environment'
    $envJson = & conda env list --json
    if ($LASTEXITCODE -ne 0) { throw 'Cannot list Conda environments.' }
    $envMatches = @((($envJson -join "`n") | ConvertFrom-Json).envs | Where-Object { (Split-Path -Leaf $_) -eq $EnvName })
    if ($envMatches.Count -gt 1) { throw "Multiple environments named $EnvName; resolve ambiguity first." }
    if ($envMatches.Count -eq 0) {
        Invoke-Checked 'conda' @('env','create','-f','environment.yml')
    } else {
        Write-Host "[INFO] Reusing $EnvName"
    }
    Invoke-Checked 'conda' @('run','--no-capture-output','-n',$EnvName,'python','-c','import sys; assert sys.version_info[:2] == (3, 11), sys.version')
    Write-Host '[3/6] Installing dependencies and editable package'
    Invoke-Checked 'conda' @('run','--no-capture-output','-n',$EnvName,'python','-m','pip','install','-r','requirements.txt')
    Invoke-Checked 'conda' @('run','--no-capture-output','-n',$EnvName,'python','-m','pip','install','-e','.','--no-deps')
    Write-Host '[4/6] Initializing local Git repository'
    if (-not (Test-Path '.git')) { Invoke-Checked 'git' @('init','-b','main') }
    Invoke-Checked 'git' @('status','--short')
    Write-Host '[5/6] Checking environment and package'
    Invoke-Checked 'conda' @('run','--no-capture-output','-n',$EnvName,'python','-u','scripts/check_environment.py')
    Invoke-Checked 'conda' @('run','--no-capture-output','-n',$EnvName,'python','-m','pip','check')
    Invoke-Checked 'conda' @('run','--no-capture-output','-n',$EnvName,'python','-u','-m','trustguard')
    Write-Host '[6/6] Executing tests'
    Invoke-Checked 'conda' @('run','--no-capture-output','-n',$EnvName,'python','-u','-m','pytest','-v','-s')
    Write-Host '[PASS] Local setup and tests completed. Review VS Code and GitHub steps in README.' -ForegroundColor Green
} finally { Pop-Location }
