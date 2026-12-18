param(
    [Parameter(Mandatory=$true)][ValidateSet("Backup","Install","Restore")][string]$Action,
    [Parameter(Mandatory=$true)][ValidatePattern('^QA[0-9]+$')][string]$Checkpoint,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9A-Fa-f]{8}$')][string]$ShellPid
)
# QA only. Run after checking a current screenshot and an ordinary app exit.
. .\work\bridge.ps1
$ErrorActionPreference='Stop'
$id='DDLPQ0001'
$run=Get-Content work/run.txt
$src="outputs/$id"
$rollback="outputs/rollback/$Checkpoint"
$remote="ux0:app/$id"
function Confirm-PortShell {
    $s=Invoke-VitaPortCli status
    if ($s -notmatch "^OK vita-agent-bridge 1\.1 vakern=0x0330 app=[0-9a-f]{8} pid=0x00000000 0x0 shell=00000000 pid=0x$ShellPid") {throw "Foreground changed"}
}
function Confirm-PortPackage([string]$Folder) {
    $info=Get-Content -Raw -LiteralPath "$Folder/$id.json" | ConvertFrom-Json
    $vpk="$Folder/$id.vpk"
    if($info.id -cne $id -or $info.title -cne "DDLC Plus QA" -or $info.version -cne "01.00" -or (Get-FileHash -LiteralPath $vpk).Hash -ne $info.sha256){ throw 'Wrong QA package' }
    $z=[System.IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $vpk).Path)
    try {
        $names=@('eboot.bin','sce_sys/param.sfo','sce_sys/icon0.png','media.bin','licenses.txt','sce_sys/livearea/contents/template.xml','sce_sys/livearea/contents/bg.png','sce_sys/livearea/contents/startup.png')
        if($z.Entries.Count -ne $names.Count){throw 'Wrong member count'}
        foreach($name in $names){
            $member=$z.GetEntry($name)
            if(!$member -or !$member.Length){throw "Missing $name"}
            $stream=$member.Open()
            try {if((Get-FileHash -InputStream $stream).Hash -ne $info.members.$name){throw "Local $name mismatch"}}
            finally {$stream.Dispose()}
        }
    } finally { $z.Dispose() }
    $info
}
Confirm-PortShell
$battery=Invoke-VitaPortCli battery
if($battery -notmatch 'battery (\d+)%' -or [int]$Matches[1] -lt 20){throw 'Check battery'}
$df=Invoke-VitaPortCli df ux0:
if($df -notmatch 'free=(\d+)' -or [long]$Matches[1] -lt 50000000){throw 'Check free space'}
$battery
$df
if($Action -eq 'Backup' -and !(Test-Path -LiteralPath $rollback)){
    $null=New-Item -ItemType Directory -Path $rollback
    Copy-Item -LiteralPath "$src/$id.vpk","$src/$id.json" -Destination $rollback
}
$old=Confirm-PortPackage $rollback
$new=Confirm-PortPackage $src
$eboot='eboot.bin'
foreach($member in $old.members.psobject.Properties.Name){
    if($member -ne $eboot -and $old.members.$member -ne $new.members.$member){throw "Resource changed. Stop before updating."}
}
$expect=if($Action -eq 'Restore'){$new}else{$old}
$record="$run/$Checkpoint-$Action-$(Get-Date -Format yyyyMMdd-HHmmss-fff).txt"
@($battery,$df,"$Action $id $Checkpoint","Installed VPK baseline $($expect.sha256)") | Set-Content -LiteralPath $record
foreach($member in $expect.members.psobject.Properties.Name){
    $reply=Invoke-VitaPortCli sha256 "$remote/$member"
    "$member $reply" | Tee-Object -FilePath $record -Append
    if($reply -notmatch $expect.members.$member){throw "Installed $member mismatch"}
}
$backup="$rollback/$eboot"
if($Action -eq 'Backup'){
    if(Test-Path -LiteralPath $backup){throw 'Backup already exists'}
    Invoke-VitaPortCli get "$remote/$eboot" $backup
}
if((Get-FileHash -LiteralPath $backup).Hash -ne $old.members.$eboot){throw 'Backup mismatch'}
if($Action -eq 'Backup'){"Verified $backup" | Tee-Object -FilePath $record -Append;return}
$bin=if($Action -eq 'Install'){"work/$id/$eboot"}else{$backup}
$digest=if($Action -eq 'Install'){$new.members.$eboot}else{$old.members.$eboot}
if((Get-FileHash -LiteralPath $bin).Hash -ne $digest -or $digest -eq $expect.members.$eboot){throw "Unexpected executable"}
Confirm-PortShell
$before=Invoke-VitaPortCli sha256 "$remote/$eboot"
if($before -notmatch $expect.members.$eboot){throw 'Target changed'}
Confirm-PortShell
$put=Invoke-VitaPortCli put $bin "$remote/$eboot"
$put | Tee-Object -FilePath $record -Append
$after=Invoke-VitaPortCli sha256 "$remote/$eboot"
$after | Tee-Object -FilePath $record -Append
if($put -notmatch $digest -or $after -notmatch $digest){throw "Stop and inspect executable"}
"Verified $id $digest" | Tee-Object -FilePath $record -Append
