param([switch]$FullTest, [string]$Backup, [switch]$TestUpdate)
$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
$exe=if($FullTest -or $TestUpdate){'Check-P20Lab91-Direct37-Dock.exe'}else{'Q10Pack-P20-Lab91-Direct37-Dock.exe'}
$app=[Reflection.Assembly]::LoadFile((Resolve-Path "out/q10pack/$exe").Path)
$firm=$app.GetType('Firmware',$true)
$pkg=$app.GetType('Package',$true)
$choices=@($firm.GetMethod('Choices').Invoke($null,@()) | Where-Object {$_.Internal})
if($choices.Count -ne 3 -or $choices[0].P16Power -or !$choices[1].Lab37Power -or !$choices[2].DirectUsb -or $choices[2].Lab37Power){throw 'Choice order'}
$layout=Get-Content -LiteralPath layouts/compal-cat-q10-nand-v1.json -Raw | ConvertFrom-Json
$pins=@('port/lab91/boot.sha256','port/lab91/lab37boot.sha256','port/lab91/p16boot.sha256')
$project=$null
if($FullTest){
 $project=$pkg.GetMethod('Open').Invoke($null,@((Resolve-Path $Backup).Path))
 $pkg.GetMethod('Verify').Invoke($null,@($project))
}
foreach($i in 0,1,2){
 $fw=$choices[$i].PSObject.BaseObject
 if($fw.Variant -ne @("Lab91","Lab91_DirectPower37","Lab91_DirectPowerUSB")[$i]){throw "Variant mapping"}
 $path=$pkg.GetMethod('Build').Invoke($null,@($project,$fw,(!$FullTest)))
 $kind=if($FullTest){'full'}else{'update'}
 $boot=(Get-Content -LiteralPath $pins[$i] -Raw).Trim()
 $rootPin='port/lab91/rootfs.sha256'
 $root=(Get-Content -LiteralPath $rootPin -Raw).Trim()
 if((Get-FileHash "$path/images/boot.img").Hash -ne $boot -or (Get-FileHash "$path/images/rootfs.ubi").Hash -ne $root){throw 'Unmatched images'}
 if(!(Get-Content -Encoding UTF8 -LiteralPath "$path/README.txt" -Raw).Contains($fw.ProfileNote)){throw 'Missing warning'}
 $xml=[xml](Get-Content "$path/scatter-$kind.xml" -Raw)
 $parts=@($xml.SelectNodes('//partition_index'))
 $selected=@($parts|Where-Object {$_.is_download -eq 'true'})
 if($parts.Count -ne 45 -or ($FullTest -and $selected.Count -ne 44) -or (!$FullTest -and ($selected.partition_name -join ',') -ne 'boot_a,boot_b,rootfs_a')){throw 'Unexpected layout'}
 for($j=0;$j -lt 44;$j++){
  $p=$parts[$j]; $l=$layout.partitions[$j]
  if($p.partition_name -ne $l.name -or [long]$p.linear_start_addr -ne $l.offset -or [long]$p.physical_start_addr -ne $l.offset -or [long]$p.partition_size -ne $l.bytes){throw "Bad layout $j"}
  if($p.partition_name -in 'boot_a','boot_b' -and $p.file_name -ne 'images\boot.img'){throw 'Mismatched boot slots'}
 }
 if(!(Test-Path -LiteralPath "$path/flash-$kind.xml")){throw "Missing project"}
 Write-Output "PASS $path"
}
