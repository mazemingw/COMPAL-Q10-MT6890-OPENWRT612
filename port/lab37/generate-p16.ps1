# Invoke the same embedded package builder used by the GUI. No device I/O.
$ErrorActionPreference='Stop'
$exe=Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../out/q10pack/Q10Pack-P20-Lab37.exe')
$app=[Reflection.Assembly]::LoadFile($exe.Path)
$firmware=$app.GetType('Firmware',$true)
if($firmware.GetField('Edition').GetRawConstantValue() -ne 'Lab37'){throw 'Wrong EXE revision'}
$latest=$firmware.GetMethod('Choices').Invoke($null,@()) | Where-Object { $_.P16Power } | Select-Object -First 1
if (!$latest -or $latest.Variant -ne 'Lab37_DirectPower'){throw 'Missing P16 profile'}
$folder=$app.GetType('Package',$true).GetMethod('Build').Invoke($null,@($null,$latest.PSObject.BaseObject,$true))
$folder | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot '../../out/lab37/test-p16.txt')
Write-Output $folder
