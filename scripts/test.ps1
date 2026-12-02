$ErrorActionPreference = 'Stop'
$EnvName = 'adas-trustguard-py311'
$Root = Split-Path -Parent $PSScriptRoot
function Invoke-Checked {
    param([string[]]$Arguments)
    & conda @Arguments
    if ($LASTEXITCODE -ne 0) { throw "conda failed (exit $LASTEXITCODE)." }
}
Push-Location $Root
try {
    Get-Command conda -ErrorAction Stop | Out-Null
    Write-Host '[1/4] Environment checks'
    Invoke-Checked @('run','--no-capture-output','-n',$EnvName,'python','-u','scripts/check_environment.py')
    Write-Host '[2/4] Dependency consistency'
    Invoke-Checked @('run','--no-capture-output','-n',$EnvName,'python','-m','pip','check')
    Write-Host '[3/4] Package entry point'
    Invoke-Checked @('run','--no-capture-output','-n',$EnvName,'python','-u','-m','trustguard')
    Write-Host '[4/4] Pytest suite'
    Invoke-Checked @('run','--no-capture-output','-n',$EnvName,'python','-u','-m','pytest','-v','-s')
    Write-Host '[PASS] All local checks completed.' -ForegroundColor Green
} finally { Pop-Location }
