$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$fx="$env:windir\Microsoft.NET\Framework64\v4.0.30319"
$csc=Get-ChildItem "$env:ProgramFiles\dotnet\sdk\*\Roslyn\bincore\csc.dll" | Sort-Object FullName -Descending | Select-Object -First 1
$out=New-Item -ItemType Directory -Force ../../../out/ppe7/client
dotnet $csc.FullName /noconfig /nologo /nostdlib /optimize+ /langversion:latest /utf8output /target:exe "/r:$fx\mscorlib.dll" "/r:$fx\System.dll" "/r:$fx\System.Core.dll" "/out:$out\Q10-Lab7-Test-v2.exe" Lab7Client.cs
if($LASTEXITCODE){throw 'Build failed'}
