# Verify optional bad-block planning in memory on the signed public images.
$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
$app=[Reflection.Assembly]::LoadFile((Resolve-Path 'out/q10pack/Q10Pack-P20-Lab91-Direct37-Dock.exe').Path)
$plan=$app.GetType('Package',$true).GetMethod('Plan',[Reflection.BindingFlags]'NonPublic,Static')
foreach($dir in 'boot','boot-p16','boot-lab37'){
 $b=[IO.File]::ReadAllBytes((Resolve-Path "out/lab91/$dir/boot.img"))
 foreach($slot in 'boot_a','boot_b'){
  $p=$plan.Invoke($null,@($slot,$b))
  $n=$p.Image.Length
  if($n -ge $b.Length -or ($n%262144) -ne 0 -or $n -lt 1048576){throw 'invalid boot reservation'}
  $stream=[IO.MemoryStream]::new($b,0,$n,$false)
  try{$a=(Get-FileHash -InputStream $stream).Hash}finally{$stream.Dispose()}
  $stream=[IO.MemoryStream]::new($p.Image)
  try{if((Get-FileHash -InputStream $stream).Hash -ne $a){throw 'boot prefix changed'}}finally{$stream.Dispose()}
  Write-Output "PASS $dir $slot $n $($p.Method)"
 }
}
$b=[IO.File]::ReadAllBytes((Resolve-Path 'out/lab91/rootfs.ubi'))
$p=$plan.Invoke($null,@('rootfs_a',$b))
if($p.Image.Length -gt $b.Length -or $p.UbiMinimum -le 0){throw 'UBI plan'}
Write-Output "PASS rootfs_a $($p.Image.Length) $($p.UbiMinimum) $($p.Method)"
