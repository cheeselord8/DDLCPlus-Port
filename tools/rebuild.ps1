# Local offline build. Does not access the console, the bridge or the network.
[CmdletBinding()]
param(
    [ValidateSet('Normal','QA','Both')][string]$Target='Normal',
    [switch]$VerifyOnly,
    [switch]$Regenerate,
    [switch]$Extract,
    [string]$Sdk=$env:VITASDK,
    [string]$Python
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=Split-Path -Parent $PSScriptRoot
$oldPath=$env:Path
$oldPython=$env:PYTHONPATH
$oldUtf=$env:PYTHONUTF8
$oldSdk=$env:VITASDK
Push-Location -LiteralPath $root
try {
    if (!$Python){$Python=(Get-Content 'work/python.txt' -Raw).Trim()}
    if (!$Sdk){$Sdk=Join-Path $HOME 'Documents/Codex/2026-12-05/set-up-my-real-ps-vita/work/toolchain/vita'}
    if (!(Test-Path -LiteralPath $Python -PathType Leaf)){throw 'Specify a Python executable with -Python'}
    if (!(Test-Path -LiteralPath "$Sdk/bin/arm-vita-eabi-gcc.exe" -PathType Leaf)){throw 'Specify your VitaSDK with -Sdk'}
    if ($VerifyOnly -and ($Regenerate -or $Extract)){throw 'Use -VerifyOnly alone to keep packaged game data unchanged'}
    $env:VITASDK=$Sdk
    $env:Path="$Sdk/bin;$oldPath"
    $env:PYTHONPATH="$root/work/pylib;$root/tools"
    $env:PYTHONUTF8='1'
    $out=(New-Item -ItemType Directory -Path "outputs/checks/$(Get-Date -Format yyyyMMdd-HHmmss-fff)" -Force).FullName
    function Invoke-PortPython([string]$Name,[string[]]$Flags=@()){
        $tag=($Name,($Flags -join '-') -join '').Replace('--','_')
        & $Python -B "tools/$Name.py" @Flags > "$out/$tag.txt"
        if ($LASTEXITCODE -ne 0 -or (Select-String -Quiet -Pattern '^FAIL |^ERROR |^ERR ' -Path "$out/$tag.txt")){
            throw "$Name failed. Check $out/$tag.txt"
        }
        Write-Output "Passed $Name $Flags"
    }
    Invoke-PortPython source_check
    if ($Extract) {
        $managed=(Get-ChildItem 'Doki-Doki Literature Club Plus!/*_Data/Managed' -Directory).FullName
        foreach($task in @(@('DDLC.dll','ddlc'),@('Assembly-CSharp.dll','assembly'))){
            $file=$task[0]
            $folder=$task[1]
            if (!(Test-Path -LiteralPath "work/$folder")) {
                & '.\work\ilspy\ilspycmd.cmd' -p -o "work/$folder" "$managed/$file"
                if ($LASTEXITCODE){throw "ILSpy failed for $file"}
            }
        }
        foreach($name in 'inventory','extract','parse','art','audio'){Invoke-PortPython $name}
    }
    if ($Regenerate -or $Extract) {
        Invoke-PortPython compile_game
        Invoke-PortPython locales
    }
    if ($Extract) {
        Invoke-PortPython pack
        Invoke-PortPython live
    }

    # Check source routes before assembling either executable.
    foreach($name in 'testvm','fullcheck','branches','check_credits'){Invoke-PortPython $name}
    foreach($name in 'regress','campaign','check_features','check_library','check_controls','check_title'){Invoke-PortPython $name @('--normal')}
    if ($Target -ne 'Normal') {
        if (!$VerifyOnly) {Invoke-PortPython build @('--qa')}
        Invoke-PortPython verify @('--qa')
        Invoke-PortPython check_qa @('--built')
        Invoke-PortPython check_title @('--built')
        Invoke-PortPython regress @('--built')
    }
    if ($Target -ne 'QA') {
        if (!$VerifyOnly) {Invoke-PortPython build}
        Invoke-PortPython verify
        foreach($name in 'regress','campaign','check_features','check_library','check_controls','check_title'){Invoke-PortPython $name @('--normal','--built')}
        Invoke-PortPython check_media @('--built')
        Invoke-PortPython check_scenes @('--built')
        Invoke-PortPython check_text @('--built')
    } else {
        Invoke-PortPython check_media
        Invoke-PortPython check_scenes
        Invoke-PortPython check_text
    }
    Write-Output "Logs saved under $out"
} finally {
    $env:Path=$oldPath
    $env:PYTHONPATH=$oldPython
    $env:PYTHONUTF8=$oldUtf
    $env:VITASDK=$oldSdk
    Pop-Location
}
