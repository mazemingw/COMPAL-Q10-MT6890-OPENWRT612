param([switch]$Test,[switch]$TerminalFix,[switch]$ChargeFix,[switch]$PPELab6,[switch]$PPELab6AB,[switch]$PPELab7AB,[switch]$P20Lab8,[switch]$P20Lab9,[switch]$P20Lab10,[switch]$P20Lab11,[switch]$P20Lab12,[switch]$P20Lab13,[switch]$P20Lab14,[switch]$P20Lab15,[switch]$P20Lab16,[switch]$P20Lab17,[switch]$P20Lab18,[switch]$P20Lab19,[switch]$P20Lab20,[switch]$P20Lab21,[switch]$P20Lab22,[switch]$P20Lab23,[switch]$P20Lab24,[switch]$P20Lab25,[switch]$P20Lab26,[switch]$P20Lab27,[switch]$P20Lab28,[switch]$P20Lab29,[switch]$P20Lab30,[switch]$P20Lab31,[switch]$P20Lab32,[switch]$P20Lab33,[switch]$P20Lab34,[switch]$P20Lab35,[switch]$P20Lab36,[switch]$P20Lab37,[switch]$P20Lab38,[switch]$P20Lab39,[switch]$P20Lab40,[switch]$P20Lab41,[switch]$P20Lab42,[switch]$P20Lab42P,[switch]$P20Lab43,[switch]$P20Lab44,[switch]$P20Lab45,[switch]$P20Lab46,[switch]$P20Lab47,[switch]$P20Lab48,[switch]$P20Lab49,[switch]$P20Lab50,[switch]$P20Lab51,[switch]$P20Lab52,[switch]$P20Lab53,[switch]$P20Lab54,[switch]$P20Lab55,[switch]$P20Lab56,[switch]$P20Lab57,[switch]$P20Lab58,[switch]$P20Lab59,[switch]$P20Lab60,[switch]$P20Lab61,[switch]$P20Lab62,[switch]$P20Lab63,[switch]$P20Lab64,[switch]$P20Lab65,[switch]$P20Lab66,[switch]$P20Lab67,[switch]$P20Lab68,[switch]$P20Lab69,[switch]$P20Lab70,[switch]$P20Lab71,[switch]$P20Lab72,[switch]$P20Lab73,[switch]$P20Lab74,[switch]$P20Lab75,[switch]$P20Lab76,[switch]$P20Lab77,[switch]$P20Lab78,[switch]$P20Lab79,[switch]$P20Lab80,[switch]$P20Lab81,[switch]$P20Lab82,[switch]$P20Lab83,[switch]$P20Lab84,[switch]$P20Lab85,[switch]$P20Lab86,[switch]$P20Lab87,[switch]$P20Lab88,[switch]$P20Lab89,[switch]$P20Lab90,[switch]$P20Lab91,[switch]$Early9V,[switch]$Lab37Compat,[string]$BaseDir,[string]$FirmwareDir)
$ErrorActionPreference='Stop'
if($P20Lab91 -and ($Early9V -or $Lab37Compat -or @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab91' -and $PSBoundParameters[$_] }).Count)){throw 'Select -P20Lab91 alone'}
if($P20Lab90 -and ($Early9V -or $Lab37Compat -or @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab90' -and $PSBoundParameters[$_] }).Count)){throw 'Select -P20Lab90 alone'}
if($Early9V -and !$P20Lab89){throw 'Early9V requires -P20Lab89'}
if($Lab37Compat -and !$P20Lab73 -and !$P20Lab89){throw 'Lab37Compat requires -P20Lab73 or -P20Lab89'}
if($P20Lab73 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab73' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab74 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab74' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab75 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab75' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab76 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab76' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab77 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab77' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab89 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab89' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab88 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab88' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab87 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab87' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab86 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab86' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab85 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab85' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab84 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab84' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab83 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab83' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab82 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab82' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab81 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab81' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab80 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab80' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab79 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab79' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab78 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab78' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab72 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab72' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab71 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab71' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab70 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab70' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab69 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab69' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab68 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab68' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab67 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab67' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab66 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab66' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab65 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab65' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab64 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab64' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab63 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab63' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab62 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab62' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab61 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab61' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab60 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab60' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab59 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab59' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab58 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab58' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab57 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab57' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab56 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab56' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
if($P20Lab55 -and @($PSBoundParameters.Keys | Where-Object { $_ -match '^P20Lab[0-9]+' -and $_ -ne 'P20Lab55' -and $PSBoundParameters[$_] }).Count){throw 'Select one version'}
Set-Location $PSScriptRoot
$fx="$env:windir\Microsoft.NET\Framework64\v4.0.30319"
$csc=Get-ChildItem "$env:ProgramFiles\dotnet\sdk\*\Roslyn\bincore\csc.dll" | Sort-Object FullName -Descending | Select-Object -First 1
$refs=@("mscorlib","System","System.Core","System.Xml","System.Xml.Linq","System.Xaml","WPF\WindowsBase","WPF\PresentationCore","WPF\PresentationFramework") | ForEach-Object{"/r:$fx\$_.dll"}
$out=New-Item -ItemType Directory -Force ../../out/q10pack
$base='C:\q10-openwrt-base1-20261213'
$fw='C:\q10-openwrt-product12b-20261215'
if($BaseDir){$base=(Resolve-Path -LiteralPath $BaseDir).Path}
if($FirmwareDir){$fw=(Resolve-Path -LiteralPath $FirmwareDir).Path}
$resources=@("/resource:$base\scatter-full.xml,layout.xml","/resource:$fw\flash-update.xml,entry.xml")
$assets=@{
 'boot.img'="$PSScriptRoot\..\..\out\p20\signed\boot.img"
 'rootfs.ubi'="$PSScriptRoot\..\..\out\p20\rootfs-p20.ubi"
 'DA_Q10_FULL_RECOVERY.bin'="$fw\DA_Q10_FULL_RECOVERY.bin"
 'flash.xsd'="$fw\flash.xsd"
}
$dataFile='Data.cs'
if($TerminalFix){
 $assets['rootfs.ubi']="$PSScriptRoot\..\..\out\p20-term\rootfs-p20.ubi"
 $dataFile=Join-Path $out.FullName 'Data.TerminalFix.cs'
 $src=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Data.cs')).Replace('f5a5217d5a80c7af5e7ff32bdc935df0bdd857942156ecd18669d6e07ab33b3c','5c0e8c90a37bf2b496a6c609ba9d50924bfa38aaa12405b14cbbc3fd00ba3376')
 [IO.File]::WriteAllText($dataFile,$src)
}
if($ChargeFix){
 $assets['rootfs.ubi']="$PSScriptRoot\..\..\out\p20-charge\rootfs-p20.ubi"
 $dataFile=Join-Path $out.FullName 'Data.ChargeFix.cs'
 $src=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Data.cs')).Replace('f5a5217d5a80c7af5e7ff32bdc935df0bdd857942156ecd18669d6e07ab33b3c','d6e80f7feb8ac9cc255cf62fa7576ad61e9fcd03d32e1b6b280b89e361002e16')
 [IO.File]::WriteAllText($dataFile,$src)
}
if($PPELab6 -or $PPELab6AB){
 if($TerminalFix -or $ChargeFix){throw 'Select one version'}
 $lab=Join-Path $PSScriptRoot '..\..\out\ppe6'
 $web=Join-Path $lab 'Lab6-LuCI.ubi'
 if((Get-FileHash $web).Hash -ne '9f97efc90d0bba65febcc349ab09b247ae81ee87bc7ba1f8c0f58646b06c4248'){throw 'Unexpected Lab6 image'}
 $raw=Join-Path $lab 'lab6-rootfs.ubi'
 $bytes=[IO.File]::ReadAllBytes($web)
 if(($bytes.Length % 262144) -ne 72 -or [Text.Encoding]::ASCII.GetString($bytes,$bytes.Length-72,4) -ne 'Q10S'){throw 'Footer mismatch'}
 $file=[IO.File]::Create($raw)
 try{$file.Write($bytes,0,$bytes.Length-72)}finally{$file.Dispose()}
 $assets['rootfs.ubi']=$raw
 if(!$PPELab6AB){$assets['boot-p20.img']=$assets['boot.img']}
 $assets['boot.img']=Join-Path $lab 'boot\boot.img'
 $dataFile=Join-Path $out.FullName 'Data.PPELab6.cs'
 $src=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Data.cs')).Replace('f5a5217d5a80c7af5e7ff32bdc935df0bdd857942156ecd18669d6e07ab33b3c','c70f74f154553248518d69bc609d1020d6a982188cb3b5c234bc406f9c8c653b').Replace('{"Assets/boot.img",','{"Assets/boot.img","9ff5f72dd522399b90d3f9341b7f1761b73f82cb77c0ff4961b93e6ff1887b94"},{"Assets/boot-p20.img",')
 if($PPELab6AB){
  $dataFile=Join-Path $out.FullName 'Data.PPELab6AB.cs'
  $src=$src.Replace(',{"Assets/boot-p20.img","ac9752564e40ba1dae7b5a71a006a4b297473c5f6bf2331746342532bd10b169"}','')
  if($src.Contains('boot-p20.img')){throw 'Unexpected second boot image'}
 }
 [IO.File]::WriteAllText($dataFile,$src)
}
if($PPELab7AB){
 if($TerminalFix -or $ChargeFix -or $PPELab6 -or $PPELab6AB){throw 'Select one version'}
 $lab=Join-Path $PSScriptRoot '..\..\out\ppe7'
 $assets['rootfs.ubi']=Join-Path $lab 'rootfs.ubi'
 $assets['boot.img']=Join-Path $lab 'boot\boot.img'
 $dataFile=Join-Path $out.FullName 'Data.PPELab7AB.cs'
 $src=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Data.cs')).Replace('f5a5217d5a80c7af5e7ff32bdc935df0bdd857942156ecd18669d6e07ab33b3c','74f70e395f8be225d069794208f96b6dd980559d591d599c1e60fab0472d295d').Replace('ac9752564e40ba1dae7b5a71a006a4b297473c5f6bf2331746342532bd10b169','b91b90abfec9c4c238e2749987b0551dd0a53ff54d055687d41167f0f32ff6f5')
 [IO.File]::WriteAllText($dataFile,$src)
}
if($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32 -or $P20Lab33 -or $P20Lab34 -or $P20Lab35 -or $P20Lab36 -or $P20Lab37 -or $P20Lab38 -or $P20Lab39 -or $P20Lab40 -or $P20Lab41 -or $P20Lab42 -or $P20Lab42P -or $P20Lab43 -or $P20Lab44 -or $P20Lab45 -or $P20Lab46 -or $P20Lab47 -or $P20Lab48 -or $P20Lab49 -or $P20Lab50 -or $P20Lab51 -or $P20Lab52 -or $P20Lab53 -or $P20Lab54 -or $P20Lab55 -or $P20Lab56 -or $P20Lab57 -or $P20Lab58 -or $P20Lab59 -or $P20Lab60 -or $P20Lab61 -or $P20Lab62 -or $P20Lab63 -or $P20Lab64 -or $P20Lab65 -or $P20Lab66 -or $P20Lab67 -or $P20Lab68 -or $P20Lab69 -or $P20Lab70 -or $P20Lab71 -or $P20Lab72 -or $P20Lab73 -or $P20Lab74 -or $P20Lab75 -or $P20Lab76 -or $P20Lab77 -or $P20Lab78 -or $P20Lab79 -or $P20Lab80 -or $P20Lab81 -or $P20Lab82 -or $P20Lab83 -or $P20Lab84 -or $P20Lab85 -or $P20Lab86 -or $P20Lab87 -or $P20Lab88 -or $P20Lab89 -or $P20Lab90 -or $P20Lab91){
 if($P20Lab39 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32 -or $P20Lab33 -or $P20Lab34 -or $P20Lab35 -or $P20Lab36 -or $P20Lab37 -or $P20Lab38)){throw 'Select one version'}
 if($P20Lab38 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32 -or $P20Lab33 -or $P20Lab34 -or $P20Lab35 -or $P20Lab36 -or $P20Lab37)){throw 'Select one version'}
 if($P20Lab37 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32 -or $P20Lab33 -or $P20Lab34 -or $P20Lab35 -or $P20Lab36)){throw 'Select one version'}
 if($P20Lab36 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32 -or $P20Lab33 -or $P20Lab34 -or $P20Lab35)){throw 'Select one version'}
 if($P20Lab35 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32 -or $P20Lab33 -or $P20Lab34)){throw 'Select one version'}
 if($P20Lab34 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32 -or $P20Lab33)){throw 'Select one version'}
 if($P20Lab33 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31 -or $P20Lab32)){throw 'Select one version'}
 if($P20Lab32 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30 -or $P20Lab31)){throw 'Select one version'}
 if($P20Lab31 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29 -or $P20Lab30)){throw 'Select one version'}
 if($P20Lab30 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28 -or $P20Lab29)){throw 'Select one version'}
 if($P20Lab29 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27 -or $P20Lab28)){throw 'Select one version'}
 if($P20Lab28 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26 -or $P20Lab27)){throw 'Select one version'}
 if($P20Lab27 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25 -or $P20Lab26)){throw 'Select one version'}
 if($P20Lab26 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24 -or $P20Lab25)){throw 'Select one version'}
 if($P20Lab25 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23 -or $P20Lab24)){throw 'Select one version'}
 if($P20Lab24 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22 -or $P20Lab23)){throw 'Select one version'}
 if($P20Lab23 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21 -or $P20Lab22)){throw 'Select one version'}
 if($P20Lab22 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20 -or $P20Lab21)){throw 'Select one version'}
 if($P20Lab21 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19 -or $P20Lab20)){throw 'Select one version'}
 if($P20Lab20 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18 -or $P20Lab19)){throw 'Select one version'}
 if($P20Lab19 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17 -or $P20Lab18)){throw 'Select one version'}
 if($P20Lab18 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16 -or $P20Lab17)){throw 'Select one version'}
 if($P20Lab17 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15 -or $P20Lab16)){throw 'Select one version'}
 if($P20Lab16 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14 -or $P20Lab15)){throw 'Select one version'}
 if($P20Lab15 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13 -or $P20Lab14)){throw 'Select one version'}
 if($P20Lab14 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12 -or $P20Lab13)){throw 'Select one version'}
 if($P20Lab13 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11 -or $P20Lab12)){throw 'Select one version'}
 if($P20Lab12 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10 -or $P20Lab11)){throw 'Select one version'}
 if($P20Lab11 -and ($P20Lab8 -or $P20Lab9 -or $P20Lab10)){throw 'Select one version'}
 if(($P20Lab8 -and $P20Lab9) -or ($P20Lab10 -and ($P20Lab8 -or $P20Lab9))){throw 'Select one version'}
 $variant=if($P20Lab91){'lab91'}elseif($P20Lab90){'lab90'}elseif($Early9V){'lab89e'}elseif($P20Lab89){'lab89-compat'}elseif($P20Lab88){'lab88'}elseif($P20Lab87){'lab87'}elseif($P20Lab86){'lab86'}elseif($P20Lab85){'lab85'}elseif($P20Lab84){'lab84'}elseif($P20Lab83){'lab83'}elseif($P20Lab82){'lab82'}elseif($P20Lab81){'lab81'}elseif($P20Lab80){'lab80'}elseif($P20Lab79){'lab79'}elseif($P20Lab78){'lab78'}elseif($P20Lab77){'lab77'}elseif($P20Lab76){'lab76'}elseif($P20Lab75){'lab75'}elseif($P20Lab74){'lab74'}elseif($P20Lab73){'lab73'}elseif($P20Lab72){'lab72'}elseif($P20Lab71){'lab71'}elseif($P20Lab70){'lab70'}elseif($P20Lab69){'lab69'}elseif($P20Lab68){'lab68'}elseif($P20Lab67){'lab67'}elseif($P20Lab66){'lab66'}elseif($P20Lab65){'lab65'}elseif($P20Lab64){'lab64'}elseif($P20Lab63){'lab63'}elseif($P20Lab62){'lab62'}elseif($P20Lab61){'lab61'}elseif($P20Lab60){'lab60'}elseif($P20Lab59){'lab59'}elseif($P20Lab58){'lab58'}elseif($P20Lab57){'lab57'}elseif($P20Lab56){'lab56'}elseif($P20Lab55){'lab55'}elseif($P20Lab54){'lab54'}elseif($P20Lab53){'lab53'}elseif($P20Lab52){'lab52'}elseif($P20Lab51){'lab51'}elseif($P20Lab50){'lab50'}elseif($P20Lab49){'lab49'}elseif($P20Lab48){'lab48'}elseif($P20Lab47){'lab47'}elseif($P20Lab46){'lab46'}elseif($P20Lab45){'lab45'}elseif($P20Lab44){'lab44'}elseif($P20Lab43){'lab43'}elseif($P20Lab42P){'lab42p'}elseif($P20Lab42){'lab42'}elseif($P20Lab41){'lab41'}elseif($P20Lab40){'lab40'}elseif($P20Lab39){'lab39'}elseif($P20Lab38){'lab38'}elseif($P20Lab37){'lab37'}elseif($P20Lab36){'lab36'}elseif($P20Lab35){'lab35'}elseif($P20Lab34){'lab34'}elseif($P20Lab33){'lab33'}elseif($P20Lab32){'lab32'}elseif($P20Lab31){'lab31'}elseif($P20Lab30){'lab30'}elseif($P20Lab29){'lab29'}elseif($P20Lab28){'lab28'}elseif($P20Lab27){'lab27'}elseif($P20Lab26){'lab26'}elseif($P20Lab25){'lab25'}elseif($P20Lab24){'lab24'}elseif($P20Lab23){'lab23'}elseif($P20Lab22){'lab22'}elseif($P20Lab21){'lab21'}elseif($P20Lab20){'lab20'}elseif($P20Lab19){'lab19'}elseif($P20Lab18){'lab18'}elseif($P20Lab17){'lab17'}elseif($P20Lab16){'lab16'}elseif($P20Lab15){'lab15'}elseif($P20Lab14){'lab14'}elseif($P20Lab13){'lab13'}elseif($P20Lab12){'lab12'}elseif($P20Lab11){'lab11'}elseif($P20Lab10){'lab10'}elseif($P20Lab9){'lab9'}else{'p20r5'}
 $tag=if($P20Lab91){'Lab91'}elseif($P20Lab90){'Lab90'}elseif($Early9V){'Lab89E'}elseif($P20Lab89){'Lab89D'}elseif($P20Lab88){'Lab88'}elseif($P20Lab87){'Lab87'}elseif($P20Lab86){'Lab86'}elseif($P20Lab85){'Lab85'}elseif($P20Lab84){'Lab84'}elseif($P20Lab83){'Lab83'}elseif($P20Lab82){'Lab82'}elseif($P20Lab81){'Lab81'}elseif($P20Lab80){'Lab80'}elseif($P20Lab79){'Lab79'}elseif($P20Lab78){'Lab78'}elseif($P20Lab77){'Lab77'}elseif($P20Lab76){'Lab76'}elseif($P20Lab75){'Lab75'}elseif($P20Lab74){'Lab74'}elseif($P20Lab73){'Lab73'}elseif($P20Lab72){'Lab72'}elseif($P20Lab71){'Lab71'}elseif($P20Lab70){'Lab70'}elseif($P20Lab69){'Lab69'}elseif($P20Lab68){'Lab68'}elseif($P20Lab67){'Lab67'}elseif($P20Lab66){'Lab66'}elseif($P20Lab65){'Lab65'}elseif($P20Lab64){'Lab64'}elseif($P20Lab63){'Lab63'}elseif($P20Lab62){'Lab62'}elseif($P20Lab61){'Lab61'}elseif($P20Lab60){'Lab60'}elseif($P20Lab59){'Lab59'}elseif($P20Lab58){'Lab58'}elseif($P20Lab57){'Lab57'}elseif($P20Lab56){'Lab56'}elseif($P20Lab55){'Lab55'}elseif($P20Lab54){'Lab54'}elseif($P20Lab53){'Lab53'}elseif($P20Lab52){'Lab52'}elseif($P20Lab51){'Lab51'}elseif($P20Lab50){'Lab50'}elseif($P20Lab49){'Lab49'}elseif($P20Lab48){'Lab48'}elseif($P20Lab47){'Lab47'}elseif($P20Lab46){'Lab46'}elseif($P20Lab45){'Lab45'}elseif($P20Lab44){'Lab44'}elseif($P20Lab43){'Lab43'}elseif($P20Lab42P){'Lab42P'}elseif($P20Lab42){'Lab42'}elseif($P20Lab41){'Lab41'}elseif($P20Lab40){'Lab40'}elseif($P20Lab39){'Lab39'}elseif($P20Lab38){'Lab38'}elseif($P20Lab37){'Lab37'}elseif($P20Lab36){'Lab36'}elseif($P20Lab35){'Lab35'}elseif($P20Lab34){'Lab34'}elseif($P20Lab33){'Lab33'}elseif($P20Lab32){'Lab32'}elseif($P20Lab31){'Lab31'}elseif($P20Lab30){'Lab30'}elseif($P20Lab29){'Lab29'}elseif($P20Lab28){'Lab28'}elseif($P20Lab27){'Lab27'}elseif($P20Lab26){'Lab26'}elseif($P20Lab25){'Lab25'}elseif($P20Lab24){'Lab24'}elseif($P20Lab23){'Lab23'}elseif($P20Lab22){'Lab22'}elseif($P20Lab21){'Lab21'}elseif($P20Lab20){'Lab20'}elseif($P20Lab19){'Lab19'}elseif($P20Lab18){'Lab18'}elseif($P20Lab17){'Lab17'}elseif($P20Lab16){'Lab16'}elseif($P20Lab15){'Lab15'}elseif($P20Lab14){'Lab14'}elseif($P20Lab13){'Lab13'}elseif($P20Lab12){'Lab12'}elseif($P20Lab11){'Lab11'}elseif($P20Lab10){'Lab10'}elseif($P20Lab9){'Lab9'}else{'Lab8'}
 if($TerminalFix -or $ChargeFix -or $PPELab6 -or $PPELab6AB -or $PPELab7AB){throw 'Select one version'}
 $assets['rootfs.ubi']=Join-Path $PSScriptRoot "..\..\out\$variant\rootfs.ubi"
 $assets['boot.img']=Join-Path $PSScriptRoot "..\..\out\$variant\boot\boot.img"
 $dataFile=Join-Path $out.FullName "Data.P20$tag.cs"
 $rawHash=(Get-Content -LiteralPath (Join-Path $PSScriptRoot "..\..\port\$variant\rootfs.sha256") -Raw).Trim()
 if($rawHash -cnotmatch '^[a-f0-9]{64}$'){throw 'Invalid Lab release hash'}
 $bootHash=(Get-Content -LiteralPath (Join-Path $PSScriptRoot "..\..\port\$variant\boot.sha256") -Raw).Trim()
 if($bootHash -cnotmatch '^[a-f0-9]{64}$'){throw 'Invalid Lab kernel hash'}
 $src=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Data.cs')).Replace('f5a5217d5a80c7af5e7ff32bdc935df0bdd857942156ecd18669d6e07ab33b3c',$rawHash)
 $src=$src.Replace('ac9752564e40ba1dae7b5a71a006a4b297473c5f6bf2331746342532bd10b169',$bootHash)
 if($P20Lab31 -or $P20Lab32 -or $P20Lab33 -or $P20Lab34 -or $P20Lab35 -or $P20Lab36 -or $P20Lab37 -or $P20Lab38 -or $P20Lab39 -or $P20Lab40 -or $P20Lab41 -or $P20Lab42 -or $P20Lab42P -or $P20Lab43 -or $P20Lab44 -or $P20Lab45 -or $P20Lab46 -or $P20Lab47 -or $P20Lab48 -or $P20Lab49 -or $P20Lab50 -or $P20Lab51 -or $P20Lab52 -or $P20Lab53 -or $P20Lab54 -or $P20Lab55 -or $P20Lab56 -or $P20Lab57 -or $P20Lab58 -or $P20Lab59 -or $P20Lab60 -or $P20Lab61 -or $P20Lab62 -or $P20Lab63 -or $P20Lab64 -or $P20Lab65 -or $P20Lab66 -or $P20Lab67 -or $P20Lab68 -or $P20Lab69 -or $P20Lab70 -or $P20Lab71 -or $P20Lab72 -or $P20Lab73 -or $P20Lab74 -or $P20Lab75 -or $P20Lab76 -or $P20Lab77 -or $P20Lab78 -or $P20Lab79 -or $P20Lab80 -or $P20Lab81 -or $P20Lab82 -or $P20Lab83 -or $P20Lab84 -or $P20Lab85 -or $P20Lab86 -or $P20Lab87 -or $P20Lab88 -or $P20Lab89 -or $P20Lab90 -or $P20Lab91){
  $assets['boot-p16.img']=Join-Path $PSScriptRoot "..\..\out\$variant\boot-p16\boot.img"
  $ph=(Get-Content "..\..\port\$variant\p16boot.sha256" -Raw).Trim()
  if($ph -cnotmatch '^[0-9a-f]{64}$'){throw 'Invalid P16 variant'}
  $src=$src.Replace('{"Assets/boot.img",','{"Assets/boot-p16.img","'+$ph+'"},{"Assets/boot.img",')
 }
 if($P20Lab89 -or $P20Lab90 -or $P20Lab91){
  $assets['boot-p16-lab37.img']=Join-Path $PSScriptRoot "..\..\out\$variant\boot-lab37\boot.img"
  $pin=(Get-Content -LiteralPath "..\..\port\$variant\lab37boot.sha256" -Raw).Trim()
  if($pin -cnotmatch '^[0-9a-f]{64}$' -or $pin -in @($ph,$bootHash) -or $ph -eq $bootHash){throw 'Invalid direct power boot pins'}
  $src=$src.Replace('{"Assets/boot.img",','{"Assets/boot-p16-lab37.img","'+$pin+'"},{"Assets/boot.img",')
 }elseif($Lab37Compat){
  $dataFile=Join-Path $out.FullName 'Data.P20Lab73-Direct37.cs'
  $assets.Remove('boot-p16.img')
  $src=$src.Replace('{"Assets/boot-p16.img","'+$ph+'"},','')
  $extra=@{'boot-p16-lab37.img'='boot-lab37\boot.img'; 'boot-p16-usb.img'='boot-lab73\boot.img'; 'rootfs-usb.ubi'='rootfs.ubi'}
  foreach($name in $extra.Keys){
   $assets[$name]=Join-Path $PSScriptRoot "..\..\out\lab73-compat\$($extra[$name])"
   $pin=(Get-Content -LiteralPath "..\..\port\lab73-compat\$name.sha256" -Raw).Trim()
   if($pin -cnotmatch '^[a-f0-9]{64}$' -or $pin -in @($rawHash,$bootHash,$ph)){throw "Invalid compatibility pin: $name"}
   $src=$src.Replace('{"Assets/boot.img",','{"Assets/'+$name+'","'+$pin+'"},{"Assets/boot.img",')
  }
 }
 [IO.File]::WriteAllText($dataFile,$src)
}
$data=Get-Content -LiteralPath $dataFile -Raw
foreach($pair in $assets.GetEnumerator()){
 $hash=(Get-FileHash -LiteralPath $pair.Value).Hash.ToLower()
 if(!$data.Contains('{"Assets/'+$pair.Key+'","'+$hash+'"}')){throw "Asset mismatch $($pair.Key)"}
 $gz=Join-Path $out.FullName "$hash.gz"
 if(!(Test-Path -LiteralPath $gz)){
  $inputFile=[IO.File]::OpenRead($pair.Value)
  $target=[IO.File]::Create($gz)
  $stream=[IO.Compression.GZipStream]::new($target,[IO.Compression.CompressionMode]::Compress)
  try{$inputFile.CopyTo($stream)}finally{$stream.Dispose();$target.Dispose();$inputFile.Dispose()}
 }
 $resources+="/resource:$gz,$($pair.Key)"
}
$opts=@('/nologo','/nostdlib','/langversion:latest','/optimize+','/utf8output','Package.cs','BadBlocks.cs',$dataFile,'Firmware.cs')
if($PPELab6AB){$opts+='/define:PPE_LAB6_AB'}
if($PPELab7AB){$opts+='/define:PPE_LAB7_AB'}
if($P20Lab8){$opts+='/define:P20_LAB8'}
if($P20Lab9){$opts+='/define:P20_LAB9'}
if($P20Lab10){$opts+='/define:P20_LAB10'}
if($P20Lab11){$opts+='/define:P20_LAB11'}
if($P20Lab12){$opts+='/define:P20_LAB12'}
if($P20Lab13){$opts+='/define:P20_LAB13'}
if($P20Lab29){$opts+='/define:P20_LAB29'}
if($P20Lab39){$opts+='/define:P20_LAB39'}
if($P20Lab40){$opts+='/define:P20_LAB40'}
if($P20Lab41){$opts+='/define:P20_LAB41'}
if($P20Lab42){$opts+='/define:P20_LAB42'}
if($P20Lab42P){$opts+='/define:P20_LAB42P'}
if($P20Lab43){$opts+='/define:P20_LAB43'}
if($P20Lab44){$opts+='/define:P20_LAB44'}
if($P20Lab45){$opts+='/define:P20_LAB45'}
if($P20Lab46){$opts+='/define:P20_LAB46'}
if($P20Lab47){$opts+='/define:P20_LAB47'}
if($P20Lab48){$opts+='/define:P20_LAB48'}
if($P20Lab49){$opts+='/define:P20_LAB49'}
if($P20Lab50){$opts+='/define:P20_LAB50'}
if($P20Lab51){$opts+='/define:P20_LAB51'}
if($P20Lab52){$opts+='/define:P20_LAB52'}
if($P20Lab54){$opts+='/define:P20_LAB54'}
if($P20Lab73){$opts+='/define:P20_LAB73'}
if($P20Lab74){$opts+='/define:P20_LAB74'}
if($P20Lab75){$opts+='/define:P20_LAB75'}
if($P20Lab76){$opts+='/define:P20_LAB76'}
if($P20Lab77){$opts+='/define:P20_LAB77'}
if($P20Lab91){$opts+='/define:P20_LAB91'}
if($P20Lab90){$opts+='/define:P20_LAB90'}
if($P20Lab89){$opts+='/define:P20_LAB89'}
if($Early9V){$opts+='/define:P20_LAB89E'}
if($P20Lab88){$opts+='/define:P20_LAB88'}
if($P20Lab87){$opts+='/define:P20_LAB87'}
if($P20Lab86){$opts+='/define:P20_LAB86'}
if($P20Lab85){$opts+='/define:P20_LAB85'}
if($P20Lab84){$opts+='/define:P20_LAB84'}
if($P20Lab83){$opts+='/define:P20_LAB83'}
if($P20Lab82){$opts+='/define:P20_LAB82'}
if($P20Lab81){$opts+='/define:P20_LAB81'}
if($P20Lab80){$opts+='/define:P20_LAB80'}
if($P20Lab79){$opts+='/define:P20_LAB79'}
if($P20Lab78){$opts+='/define:P20_LAB78'}
if($Lab37Compat -or $P20Lab89 -or $P20Lab90 -or $P20Lab91){$opts+='/define:P16_LAB37_COMPAT'}
if($P20Lab72){$opts+='/define:P20_LAB72'}
if($P20Lab71){$opts+='/define:P20_LAB71'}
if($P20Lab70){$opts+='/define:P20_LAB70'}
if($P20Lab69){$opts+='/define:P20_LAB69'}
if($P20Lab68){$opts+='/define:P20_LAB68'}
if($P20Lab67){$opts+='/define:P20_LAB67'}
if($P20Lab66){$opts+='/define:P20_LAB66'}
if($P20Lab65){$opts+='/define:P20_LAB65'}
if($P20Lab64){$opts+='/define:P20_LAB64'}
if($P20Lab63){$opts+='/define:P20_LAB63'}
if($P20Lab62){$opts+='/define:P20_LAB62'}
if($P20Lab61){$opts+='/define:P20_LAB61'}
if($P20Lab60){$opts+='/define:P20_LAB60'}
if($P20Lab59){$opts+='/define:P20_LAB59'}
if($P20Lab58){$opts+='/define:P20_LAB58'}
if($P20Lab57){$opts+='/define:P20_LAB57'}
if($P20Lab56){$opts+='/define:P20_LAB56'}
if($P20Lab55){$opts+='/define:P20_LAB55'}
if($P20Lab53){$opts+='/define:P20_LAB53'}
if($P20Lab38){$opts+='/define:P20_LAB38'}
if($P20Lab37){$opts+='/define:P20_LAB37'}
if($P20Lab36){$opts+='/define:P20_LAB36'}
if($P20Lab35){$opts+='/define:P20_LAB35'}
if($P20Lab34){$opts+='/define:P20_LAB34'}
if($P20Lab33){$opts+='/define:P20_LAB33'}
if($P20Lab32){$opts+='/define:P20_LAB32'}
if($P20Lab31){$opts+='/define:P20_LAB31'}
if($P20Lab30){$opts+='/define:P20_LAB30'}
elseif($P20Lab28){$opts+='/define:P20_LAB28'}
elseif($P20Lab27){$opts+='/define:P20_LAB27'}
elseif($P20Lab26){$opts+='/define:P20_LAB26'}
elseif($P20Lab25){$opts+='/define:P20_LAB25'}
elseif($P20Lab24){$opts+='/define:P20_LAB24'}
elseif($P20Lab23){$opts+='/define:P20_LAB23'}
elseif($P20Lab22){$opts+='/define:P20_LAB22'}
elseif($P20Lab21){$opts+='/define:P20_LAB21'}
elseif($P20Lab20){$opts+='/define:P20_LAB20'}
elseif($P20Lab19){$opts+='/define:P20_LAB19'}
elseif($P20Lab18){$opts+='/define:P20_LAB18'}
if($P20Lab17){$opts+='/define:P20_LAB17'}
if($P20Lab16){$opts+='/define:P20_LAB16'}
if($P20Lab15){$opts+='/define:P20_LAB15'}
if($P20Lab14){$opts+='/define:P20_LAB14'}
if($Test){
 $testName=if($PPELab7AB){'Check-PPELab7AB.exe'}elseif($PPELab6AB){'Check-PPELab6AB.exe'}elseif($PPELab6){'Check-PPELab6.exe'}else{'Check.exe'}
 if($P20Lab8){$testName='Check-P20Lab8.exe'}
 if($P20Lab9){$testName='Check-P20Lab9.exe'}
 if($P20Lab10){$testName='Check-P20Lab10.exe'}
 if($P20Lab11){$testName='Check-P20Lab11.exe'}
 if($P20Lab12){$testName='Check-P20Lab12.exe'}
 if($P20Lab13){$testName='Check-P20Lab13.exe'}
 if($P20Lab29){$testName='Check-P20Lab29.exe'}
 if($P20Lab39){$testName='Check-P20Lab39.exe'}
 if($P20Lab40){$testName='Check-P20Lab40.exe'}
 if($P20Lab41){$testName='Check-P20Lab41.exe'}
 if($P20Lab42){$testName='Check-P20Lab42.exe'}
 if($P20Lab42P){$testName='Check-P20Lab42P.exe'}
 if($P20Lab43){$testName='Check-P20Lab43.exe'}
 if($P20Lab44){$testName='Check-P20Lab44.exe'}
 if($P20Lab45){$testName='Check-P20Lab45.exe'}
 if($P20Lab46){$testName='Check-P20Lab46.exe'}
 if($P20Lab47){$testName='Check-P20Lab47.exe'}
 if($P20Lab48){$testName='Check-P20Lab48.exe'}
 if($P20Lab49){$testName='Check-P20Lab49.exe'}
 if($P20Lab50){$testName='Check-P20Lab50.exe'}
 if($P20Lab51){$testName='Check-P20Lab51.exe'}
 if($P20Lab52){$testName='Check-P20Lab52.exe'}
 if($P20Lab54){$testName='Check-P20Lab54.exe'}
 if($P20Lab73){$testName='Check-P20Lab73.exe'}
 if($P20Lab74){$testName='Check-P20Lab74.exe'}
 if($P20Lab75){$testName='Check-P20Lab75.exe'}
 if($P20Lab76){$testName='Check-P20Lab76.exe'}
 if($P20Lab77){$testName='Check-P20Lab77.exe'}
 if($P20Lab91){$testName='Check-P20Lab91-Direct37-Dock.exe'}elseif($P20Lab90){$testName='Check-P20Lab90-Direct37-Dock.exe'}elseif($Early9V){$testName='Check-P20Lab89E-Direct37-Dock.exe'}elseif($P20Lab89){$testName='Check-P20Lab89-Direct37-Dock.exe'}
 if($P20Lab88){$testName='Check-P20Lab88.exe'}
 if($P20Lab87){$testName='Check-P20Lab87.exe'}
 if($P20Lab86){$testName='Check-P20Lab86.exe'}
 if($P20Lab85){$testName='Check-P20Lab85.exe'}
 if($P20Lab84){$testName='Check-P20Lab84.exe'}
 if($P20Lab83){$testName='Check-P20Lab83.exe'}
 if($P20Lab82){$testName='Check-P20Lab82.exe'}
 if($P20Lab81){$testName='Check-P20Lab81.exe'}
 if($P20Lab80){$testName='Check-P20Lab80.exe'}
 if($P20Lab79){$testName='Check-P20Lab79.exe'}
 if($P20Lab78){$testName='Check-P20Lab78.exe'}
 if($Lab37Compat -and $P20Lab73){$testName='Check-P20Lab73-Direct37-Dock.exe'}
 if($P20Lab72){$testName='Check-P20Lab72.exe'}
 if($P20Lab71){$testName='Check-P20Lab71.exe'}
 if($P20Lab70){$testName='Check-P20Lab70.exe'}
 if($P20Lab69){$testName='Check-P20Lab69.exe'}
 if($P20Lab68){$testName='Check-P20Lab68.exe'}
 if($P20Lab67){$testName='Check-P20Lab67.exe'}
 if($P20Lab66){$testName='Check-P20Lab66.exe'}
 if($P20Lab65){$testName='Check-P20Lab65.exe'}
 if($P20Lab64){$testName='Check-P20Lab64.exe'}
 if($P20Lab63){$testName='Check-P20Lab63.exe'}
 if($P20Lab62){$testName='Check-P20Lab62.exe'}
if($P20Lab61){$testName='Check-P20Lab61.exe'}
 if($P20Lab60){$testName='Check-P20Lab60.exe'}
 if($P20Lab59){$testName='Check-P20Lab59.exe'}
 if($P20Lab58){$testName='Check-P20Lab58.exe'}
 if($P20Lab57){$testName='Check-P20Lab57.exe'}
 if($P20Lab56){$testName='Check-P20Lab56.exe'}
 if($P20Lab55){$testName='Check-P20Lab55.exe'}
 if($P20Lab53){$testName='Check-P20Lab53.exe'}
 if($P20Lab38){$testName='Check-P20Lab38.exe'}
 if($P20Lab37){$testName='Check-P20Lab37.exe'}
 if($P20Lab36){$testName='Check-P20Lab36.exe'}
 if($P20Lab35){$testName='Check-P20Lab35.exe'}
 if($P20Lab34){$testName='Check-P20Lab34.exe'}
 if($P20Lab33){$testName='Check-P20Lab33.exe'}
 if($P20Lab32){$testName='Check-P20Lab32.exe'}
 if($P20Lab31){$testName='Check-P20Lab31.exe'}
 if($P20Lab30){$testName='Check-P20Lab30.exe'}
 elseif($P20Lab28){$testName='Check-P20Lab28.exe'}
 elseif($P20Lab27){$testName='Check-P20Lab27.exe'}
 elseif($P20Lab26){$testName='Check-P20Lab26.exe'}
 elseif($P20Lab25){$testName='Check-P20Lab25.exe'}
 elseif($P20Lab24){$testName='Check-P20Lab24.exe'}
 elseif($P20Lab23){$testName='Check-P20Lab23.exe'}
 elseif($P20Lab22){$testName='Check-P20Lab22.exe'}
 elseif($P20Lab21){$testName='Check-P20Lab21.exe'}
 elseif($P20Lab20){$testName='Check-P20Lab20.exe'}
 elseif($P20Lab19){$testName='Check-P20Lab19.exe'}
 elseif($P20Lab18){$testName='Check-P20Lab18.exe'}
 if($P20Lab17){$testName='Check-P20Lab17.exe'}
 if($P20Lab16){$testName='Check-P20Lab16.exe'}
 if($P20Lab15){$testName='Check-P20Lab15.exe'}
 if($P20Lab14){$testName='Check-P20Lab14.exe'}
 dotnet $csc.FullName /noconfig @opts @refs @resources /define:Q10TEST /target:exe "/out:$out\$testName" Check.cs
}else{
 $exe=if($TerminalFix){'Q10Pack-P20-TerminalFix.exe'}else{'Q10Pack.exe'}
 if($ChargeFix){$exe='Q10Pack-P20-R3.exe'}
 if($PPELab6){$exe='Q10Pack-P20-PPE-Lab6.exe'}
 if($PPELab6AB){$exe='Q10Pack-P20-PPE-Lab6-AB.exe'}
 if($PPELab7AB){$exe='Q10Pack-P20-PPE-Lab7-AB.exe'}
 if($P20Lab8){$exe='Q10Pack-P20-Lab8.exe'}
 if($P20Lab9){$exe='Q10Pack-P20-Lab9.exe'}
 if($P20Lab10){$exe='Q10Pack-P20-Lab10.exe'}
 if($P20Lab11){$exe='Q10Pack-P20-Lab11.exe'}
 if($P20Lab12){$exe='Q10Pack-P20-Lab12.exe'}
 if($P20Lab13){$exe='Q10Pack-P20-Lab13.exe'}
 if($P20Lab29){$exe='Q10Pack-P20-Lab29.exe'}
 if($P20Lab39){$exe='Q10Pack-P20-Lab39.exe'}
 if($P20Lab40){$exe='Q10Pack-P20-Lab40.exe'}
 if($P20Lab41){$exe='Q10Pack-P20-Lab41.exe'}
 if($P20Lab42){$exe='Q10Pack-P20-Lab42.exe'}
 if($P20Lab42P){$exe='Q10Pack-P20-Lab42P.exe'}
 if($P20Lab43){$exe='Q10Pack-P20-Lab43.exe'}
 if($P20Lab44){$exe='Q10Pack-P20-Lab44.exe'}
 if($P20Lab45){$exe='Q10Pack-P20-Lab45.exe'}
 if($P20Lab46){$exe='Q10Pack-P20-Lab46.exe'}
 if($P20Lab47){$exe='Q10Pack-P20-Lab47.exe'}
 if($P20Lab48){$exe='Q10Pack-P20-Lab48.exe'}
 if($P20Lab49){$exe='Q10Pack-P20-Lab49.exe'}
 if($P20Lab50){$exe='Q10Pack-P20-Lab50.exe'}
 if($P20Lab51){$exe='Q10Pack-P20-Lab51.exe'}
 if($P20Lab52){$exe='Q10Pack-P20-Lab52.exe'}
 if($P20Lab54){$exe='Q10Pack-P20-Lab54.exe'}
 if($P20Lab73){$exe='Q10Pack-P20-Lab73.exe'}
 if($P20Lab74){$exe='Q10Pack-P20-Lab74.exe'}
 if($P20Lab75){$exe='Q10Pack-P20-Lab75.exe'}
 if($P20Lab76){$exe='Q10Pack-P20-Lab76.exe'}
 if($P20Lab77){$exe='Q10Pack-P20-Lab77.exe'}
 if($P20Lab91){$exe='Q10Pack-P20-Lab91-Direct37-Dock.exe'}elseif($P20Lab90){$exe='Q10Pack-P20-Lab90-Direct37-Dock.exe'}elseif($Early9V){$exe='Q10Pack-P20-Lab89E-Direct37-Dock.exe'}elseif($P20Lab89){$exe='Q10Pack-P20-Lab89-Direct37-Dock.exe'}
 if($P20Lab88){$exe='Q10Pack-P20-Lab88.exe'}
 if($P20Lab87){$exe='Q10Pack-P20-Lab87.exe'}
 if($P20Lab86){$exe='Q10Pack-P20-Lab86.exe'}
 if($P20Lab85){$exe='Q10Pack-P20-Lab85.exe'}
 if($P20Lab84){$exe='Q10Pack-P20-Lab84.exe'}
 if($P20Lab83){$exe='Q10Pack-P20-Lab83.exe'}
 if($P20Lab82){$exe='Q10Pack-P20-Lab82.exe'}
 if($P20Lab81){$exe='Q10Pack-P20-Lab81.exe'}
 if($P20Lab80){$exe='Q10Pack-P20-Lab80.exe'}
 if($P20Lab79){$exe='Q10Pack-P20-Lab79.exe'}
 if($P20Lab78){$exe='Q10Pack-P20-Lab78.exe'}
 if($Lab37Compat -and $P20Lab73){$exe='Q10Pack-P20-Lab73-Direct37-Dock.exe'}
 if($P20Lab72){$exe='Q10Pack-P20-Lab72.exe'}
 if($P20Lab71){$exe='Q10Pack-P20-Lab71.exe'}
 if($P20Lab70){$exe='Q10Pack-P20-Lab70.exe'}
 if($P20Lab69){$exe='Q10Pack-P20-Lab69.exe'}
 if($P20Lab68){$exe='Q10Pack-P20-Lab68.exe'}
 if($P20Lab67){$exe='Q10Pack-P20-Lab67.exe'}
 if($P20Lab66){$exe='Q10Pack-P20-Lab66.exe'}
 if($P20Lab65){$exe='Q10Pack-P20-Lab65.exe'}
 if($P20Lab64){$exe='Q10Pack-P20-Lab64.exe'}
 if($P20Lab63){$exe='Q10Pack-P20-Lab63.exe'}
 if($P20Lab62){$exe='Q10Pack-P20-Lab62.exe'}
 if($P20Lab61){$exe='Q10Pack-P20-Lab61.exe'}
 if($P20Lab60){$exe='Q10Pack-P20-Lab60.exe'}
 if($P20Lab59){$exe='Q10Pack-P20-Lab59.exe'}
 if($P20Lab58){$exe='Q10Pack-P20-Lab58.exe'}
 if($P20Lab57){$exe='Q10Pack-P20-Lab57.exe'}
 if($P20Lab56){$exe='Q10Pack-P20-Lab56.exe'}
 if($P20Lab55){$exe='Q10Pack-P20-Lab55.exe'}
 if($P20Lab53){$exe='Q10Pack-P20-Lab53.exe'}
 if($P20Lab38){$exe='Q10Pack-P20-Lab38.exe'}
 if($P20Lab37){$exe='Q10Pack-P20-Lab37.exe'}
 if($P20Lab36){$exe='Q10Pack-P20-Lab36.exe'}
 if($P20Lab35){$exe='Q10Pack-P20-Lab35.exe'}
 if($P20Lab34){$exe='Q10Pack-P20-Lab34.exe'}
 if($P20Lab33){$exe='Q10Pack-P20-Lab33.exe'}
 if($P20Lab32){$exe='Q10Pack-P20-Lab32.exe'}
 if($P20Lab31){$exe='Q10Pack-P20-Lab31.exe'}
 if($P20Lab30){$exe='Q10Pack-P20-Lab30.exe'}
 elseif($P20Lab28){$exe='Q10Pack-P20-Lab28.exe'}
 elseif($P20Lab27){$exe='Q10Pack-P20-Lab27.exe'}
 elseif($P20Lab26){$exe='Q10Pack-P20-Lab26.exe'}
 elseif($P20Lab25){$exe='Q10Pack-P20-Lab25.exe'}
 elseif($P20Lab24){$exe='Q10Pack-P20-Lab24.exe'}
 elseif($P20Lab23){$exe='Q10Pack-P20-Lab23.exe'}
 elseif($P20Lab22){$exe='Q10Pack-P20-Lab22.exe'}
 elseif($P20Lab21){$exe='Q10Pack-P20-Lab21.exe'}
 elseif($P20Lab20){$exe='Q10Pack-P20-Lab20.exe'}
 elseif($P20Lab19){$exe='Q10Pack-P20-Lab19.exe'}
 elseif($P20Lab18){$exe='Q10Pack-P20-Lab18.exe'}
 if($P20Lab17){$exe='Q10Pack-P20-Lab17.exe'}
 if($P20Lab16){$exe='Q10Pack-P20-Lab16.exe'}
 if($P20Lab15){$exe='Q10Pack-P20-Lab15.exe'}
 if($P20Lab14){$exe='Q10Pack-P20-Lab14.exe'}
 dotnet $csc.FullName /noconfig @opts @refs @resources /target:winexe "/out:$out\$exe" /resource:Window.xaml,Window.xaml /win32icon:Q10Pack.ico /resource:Q10Pack.ico,Q10Pack.ico /win32manifest:app.manifest Main.cs
}
if($LASTEXITCODE){throw 'Build failed'}

