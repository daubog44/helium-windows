# Installs the package on a clean runner and checks behaviour. -Cachy: the custom build must have the three patches' effects.
param([Parameter(Mandatory)][string]$Dir, [Parameter(Mandatory)][string]$Tag, [switch]$Cachy)
$ErrorActionPreference = 'Stop'
$p = 'HKLM:\SOFTWARE\Policies\Helium'; $null = New-Item $p -Force
Set-ItemProperty $p HighEfficiencyModeEnabled 1 -Type DWord; Set-ItemProperty $p MemorySaverModeSavings 2 -Type DWord
$i = Get-Item "$Dir\helium_${Tag}_x64-mini-installer.exe"
$r = Start-Process $i.FullName -ArgumentList '--do-not-launch-chrome' -PassThru
if (-not $r.WaitForExit(180000)) { throw 'installer still running after 3 minutes' }
$app = "$env:LOCALAPPDATA\imput\Helium\Application"; $exe = "$app\chrome.exe"
if (-not (Test-Path $exe)) { throw "not installed (exit code $($r.ExitCode))" }
if (-not (Test-Path "$app\$Tag\chrome.dll")) { throw "version folder $Tag missing: $((Get-ChildItem $app).Name)" }
"Installed $Tag, signature: $((Get-AuthenticodeSignature $exe).Status)"
$t = "$PSScriptRoot\test-helium.mjs"; $bad = 0
$tests = if ($Cachy) {
  @('--mode', 'bfcache', '--bf', '1'), @('--mode', 'https'), @('--mode', 'discard', '--', '--enable-features=MemorySaverFastDiscard:time_before_discard/30s')
} else { @('--mode', 'bfcache', '--bf', '6'), @('--mode', 'https') }
foreach ($a in $tests) { "== $a"; & node $t --exe $exe @a; if ($LASTEXITCODE) { $bad++ } }
if ($bad) { throw "$bad smoke tests failed" }
'SMOKE_OK'
