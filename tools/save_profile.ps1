# Preserve private DDLP save files locally. Read only on the console.
param(
    [Parameter(Mandatory=$true)][ValidateSet("DDLPQ0001","DDLP00001")][string]$Id,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9A-Za-z_-]{1,60}$')][string]$Name,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{8}$')][string]$ShellPid
)
. .\work\bridge.ps1
$ErrorActionPreference='Stop'
function Confirm-ProfileIdle {
    $s=Invoke-VitaPortCli status
    if ($s -notmatch "^OK vita-agent-bridge 1\.1 vakern=0x0330 app=[0-9a-f]{8} pid=0x00000000 0x0 shell=00000000 pid=0x$ShellPid"){throw 'Check the foreground again'}
}
$run=Get-Content work/run.txt
$dest=Join-Path $run $Name
$remote="ux0:data/$Id"
if(Test-Path -LiteralPath $dest){throw 'Use a new snapshot name'}
Confirm-ProfileIdle
$files=@(Invoke-VitaPortCli ls $remote)
if (!($files -match '\sprofile\.sav$')){throw 'No current profile'}
$null=New-Item -ItemType Directory -Path $dest
foreach($item in $files){
    if($item -notmatch '^-\s+(\d+)\s+((?:profile|slot(?:[0-9]|[12][0-9]|3[0-7]))\.(?:sav|bak))\s*$'){continue}
    $size=[int]$Matches[1]
    $file=$Matches[2]
    $target=Join-Path $dest $file
    if($size -le 8 -or $size -gt 2000008 -or (Test-Path -LiteralPath $target)){throw "Check $file"}
    Confirm-ProfileIdle
    $null=Invoke-VitaPortCli get "$remote/$file" $target
    $hash=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
    if((Get-Item -LiteralPath $target).Length -ne $size -or (Invoke-VitaPortCli sha256 "$remote/$file") -notmatch $hash){throw "Check download $file"}
    "$hash  $file" | Add-Content -LiteralPath "$dest/hashes.txt" -Encoding ascii
    "Verified $Id/$file $size"
}
Confirm-ProfileIdle
Write-Output "Snapshot $dest"
