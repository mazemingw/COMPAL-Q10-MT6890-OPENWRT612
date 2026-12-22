param([Parameter(Mandatory=$true)][string]$Backup)
# Invoke the same embedded package builder used by the GUI. No device I/O.
$ErrorActionPreference='Stop'
$exe=Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../out/q10pack/Q10Pack-P20-Lab38.exe')
$app=[Reflection.Assembly]::LoadFile($exe.Path)
$firmware=$app.GetType('Firmware',$true)
if($firmware.GetField('Edition').GetRawConstantValue() -ne 'Lab38'){throw 'Wrong EXE revision'}
$latest=$firmware.GetMethod('Choices').Invoke($null,@()) | Where-Object { $_.P16Power } | Select-Object -First 1
if (!$latest -or $latest.Variant -ne 'Lab38_DirectPower'){throw 'Missing direct power profile'}
$latest=$latest.PSObject.BaseObject
$builder=$app.GetType('Package',$true)
$backupPath=(Resolve-Path -LiteralPath $Backup).Path
$project=$builder.GetMethod('Open').Invoke($null,@($backupPath))
$builder.GetMethod('Verify').Invoke($null,@($project))
$folder=$builder.GetMethod('Build').Invoke($null,@($project,$latest,$false))
$builder.GetMethod('ValidateOutput').Invoke($null,@($folder,$folder,$project,$latest))
$folder | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot '../../out/lab38/test-full-p16.txt')
Write-Output $folder
