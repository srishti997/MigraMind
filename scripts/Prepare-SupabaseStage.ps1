[CmdletBinding()]
param(
    [ValidateSet('Plan','Check','Reconcile','Apply','Resume')]
    [string]$Mode = 'Plan',
    [string]$CaFile = (Join-Path $env:TEMP 'migramind-19a-prod-ca-2021.crt'),
    [string]$Python = (Join-Path $env:TEMP 'migramind-18-439ad30f\Scripts\python.exe')
)
$ErrorActionPreference = 'Stop'
$Mode = (Get-Culture).TextInfo.ToTitleCase($Mode.ToLowerInvariant())
$PSNativeCommandUseErrorActionPreference = $false
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw 'Staging Python missing. Supply -Python with the staging interpreter path.'
}
$Python = (Resolve-Path -LiteralPath $Python).ProviderPath
if ($Mode -ne 'Plan') {
    if (-not (Test-Path -LiteralPath $CaFile -PathType Leaf)) {
        throw 'CA file missing. Supply -CaFile with the verified Supabase certificate path.'
    }
    $CaFile = (Resolve-Path -LiteralPath $CaFile).ProviderPath
}
Push-Location (Join-Path $PSScriptRoot '..\backend')
try {
    # Keep the terminal attached for getpass. Send progress to the host even
    # when callers capture the PowerShell success stream.
    & $Python -I -B -u .\supabase_stage.py $Mode $CaFile | ForEach-Object { Write-Host $_ }
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        Write-Warning "Staging $Mode stopped (exit $code). See the phase and diagnostic above. Reconcile before any retry."
        exit $code
    }
} finally {
    Pop-Location
}
