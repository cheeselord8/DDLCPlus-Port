param([Parameter(Mandatory=$true)][ValidateSet("DDLPQ0001","DDLP00001")][string]$Id)
. .\work\bridge.ps1
$run=Get-Content work/run.txt
$vpk=(Resolve-Path "outputs/$Id/$Id.vpk").Path
$pkg=Get-Content -Raw "outputs/$Id/$Id.json" | ConvertFrom-Json
$hash=(Get-FileHash -LiteralPath $vpk -Algorithm SHA256).Hash.ToLowerInvariant()
if ($hash -ne $pkg.sha256 -or $Id -ne $pkg.id) {throw "Local validation failed"}
$name="$Id-$($hash.Substring(0,12)).vpk"
$remote="ux0:data/$name"
$installed=Invoke-VitaPortCli ls ux0:app
$data=Invoke-VitaPortCli ls ux0:data
if ($installed -match "\s$Id$" -or $data -match "\s$Id$" -or $data -match "\s$([regex]::Escape($name))$") {throw "Occupied"}
if (($data -match '\spkg$') -and (Invoke-VitaPortCli ls ux0:data/pkg)) {throw "Occupied pkg"}
$df=Invoke-VitaPortCli df ux0:
if ($df -notmatch 'free=(\d+)' -or [long]$Matches[1] -lt 3*(Get-Item $vpk).Length) {throw "Space"}
$df
Get-FileHash $vpk | Format-List
$put=Invoke-VitaPortCli put $vpk $remote
$put
if ($put -notmatch $hash) {throw "Staging hash failed"}
$readback=Invoke-VitaPortCli sha256 $remote
$readback
if ($readback -notmatch $hash) {throw "Remote hash failed"}
@($df,$name,$hash,$put,$readback) | Set-Content "$run/$name.check.txt"
$name | Set-Content "work/$Id/staged.txt"
