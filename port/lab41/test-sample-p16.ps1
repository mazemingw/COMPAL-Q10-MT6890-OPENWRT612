param([Parameter(Mandatory=$true)][string]$Backup)
# Invoke the same embedded package builder used by the GUI. No device I/O.
$ErrorActionPreference='Stop'
$exe=Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../out/q10pack/Check-P20Lab41.exe')
$app=[Reflection.Assembly]::LoadFile($exe.Path)
$firmware=$app.GetType('Firmware',$true)
if($firmware.GetField('Edition').GetRawConstantValue() -ne 'Lab41'){throw 'Wrong EXE revision'}
$latest=$firmware.GetMethod('Choices').Invoke($null,@()) | Where-Object { $_.P16Power } | Select-Object -First 1
if (!$latest -or $latest.Variant -ne 'Lab41_DirectPower'){throw 'Missing P16 profile'}
$builder=$app.GetType('Package',$true)
$backupPath=(Resolve-Path -LiteralPath $Backup).Path
$project=$builder.GetMethod('Open').Invoke($null,@($backupPath))
$builder.GetMethod('Verify').Invoke($null,@($project))
if($project.LoaderBytes -ne 238056 -or $project.NewLayout){throw 'Wrong sample version'}
$folder=$builder.GetMethod('Build').Invoke($null,@($project,$latest.PSObject.BaseObject,$false))
$builder.GetMethod('ValidateOutput').Invoke($null,@($folder,$folder,$project,$latest.PSObject.BaseObject))
$folder | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot '../../out/lab41/test-sample-p16.txt')
Write-Output $folder
