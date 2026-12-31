# Invoke the same embedded package builder used by the GUI. No device I/O.
param([ValidateSet('Lab91')][string]$Edition='Lab91',[switch]$CheckOnly)
$ErrorActionPreference='Stop'
$exe=Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../../out/q10pack/Q10Pack-P20-$($Edition)-Direct37-Dock.exe")
$app=[Reflection.Assembly]::LoadFile($exe.Path)
$firmware=$app.GetType('Firmware',$true)
if($firmware.GetField('Edition').GetRawConstantValue() -ne $Edition){throw 'Wrong EXE revision'}
$list=@($firmware.GetMethod('Choices').Invoke($null,@())|Where-Object {$_.Internal})
if($list.Count -ne 3 -or $list[0].P16Power -or !$list[1].Lab37Power -or !$list[2].DirectUsb -or $list[2].Lab37Power){throw 'Incorrect power variants'}
foreach($i in 0,1,2){
 $fw=$list[$i]
 foreach($key in 'Assets/boot.img','Assets/rootfs.ubi'){
  $name=$fw.EmbeddedAsset($key).Substring(7)
  $unpack=[IO.Compression.GZipStream]::new($app.GetManifestResourceStream($name),[IO.Compression.CompressionMode]::Decompress)
  try{$sha=(Get-FileHash -InputStream $unpack).Hash}finally{$unpack.Dispose()}
  $pin=if($key -eq 'Assets/rootfs.ubi'){'rootfs'}elseif($i -eq 0){'boot'}elseif($i -eq 1){'lab37boot'}else{'p16boot'}
  if($sha -ne $fw.Hash($key) -or $sha -ne (Get-Content -LiteralPath "$PSScriptRoot/../lab91/$pin.sha256" -Raw).Trim()){throw $name}
  Write-Output "PASS embedded $name $sha"
 }
}
if($CheckOnly){return}
$latest=$firmware.GetField('Latest').GetValue($null)
$folder=$app.GetType('Package',$true).GetMethod('Build').Invoke($null,@($null,$latest,$true))
$folder | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot "../../out/lab91/test-update.txt")
Write-Output $folder
