param([Parameter(Mandatory=$true)][ValidateSet("DDLPQ0001","DDLP00001")][string]$Id)
. .\work\bridge.ps1
$ErrorActionPreference='Stop'
$run=Get-Content work/run.txt
$vpk=(Resolve-Path "outputs/$Id/$Id.vpk").Path
$pkg=Get-Content -Raw "outputs/$Id/$Id.json" | ConvertFrom-Json
$hash=(Get-FileHash -LiteralPath $vpk -Algorithm SHA256).Hash.ToLowerInvariant()
if ($hash -ne $pkg.sha256 -or $Id -ne $pkg.id) {throw "Local validation failed"}
$name="$Id-$($hash.Substring(0,12)).vpk"
$remote="ux0:data/$name"
$screen=Invoke-VitaPortCli status
if ($screen -notmatch '^OK vita-agent-bridge 1\.1 vakern=0x0330 app=[0-9a-f]{8} pid=0x00000000 0x0 shell=00000000 pid=0x[0-9a-f]{8}'){throw 'Check the foreground again'}
$power=Invoke-VitaPortCli battery
if ($power -notmatch 'battery (\d+)%' -or [int]$Matches[1] -lt 20){throw 'Check battery'}
$installed=Invoke-VitaPortCli ls ux0:app
$data=Invoke-VitaPortCli ls ux0:data
if (!$installed -or !$data){throw 'No listing received'}
if ($installed -match "\s$Id$" -or $data -match "\s$Id$" -or $data -match "\s$([regex]::Escape($name))$") {throw "Occupied"}
if (($data -match '\spkg$') -and (Invoke-VitaPortCli ls ux0:data/pkg)) {throw "Occupied pkg"}
$df=Invoke-VitaPortCli df ux0:
if ($df -notmatch 'free=(\d+)' -or [long]$Matches[1] -lt 3*(Get-Item $vpk).Length) {throw "Space"}
$df
$proof="$run/$name.vacant.txt"
if(Test-Path -LiteralPath $proof){throw 'Check previous staging evidence'}
@($screen,$power,$df,"Vacant ux0:app/$Id and ux0:data/$Id","Unused $remote","No occupied package directory",$hash) | Set-Content -LiteralPath $proof -Encoding ascii
if((Invoke-VitaPortCli status) -ne $screen){throw 'Screen changed'}
Get-FileHash $vpk | Format-List
$put=Invoke-VitaPortCli put $vpk $remote
$put
if ($put -notmatch $hash) {throw "Staging hash failed"}
$readback=Invoke-VitaPortCli sha256 $remote
$readback
if ($readback -notmatch $hash) {throw "Remote hash failed"}
@($df,$name,$hash,$put,$readback) | Set-Content "$run/$name.check.txt"
$name | Set-Content "work/$Id/staged.txt"
