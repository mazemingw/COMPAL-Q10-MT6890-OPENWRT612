param([Parameter(Mandatory=$true)][string]$Backup)
$ErrorActionPreference='Stop'
$exe=Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../out/q10pack/Q10Pack-P20-Lab39.exe')
$pkg=[Reflection.Assembly]::LoadFile($exe.Path).GetType('Package',$true)
$source=[IO.File]::OpenRead($Backup)
$file=[IO.Path]::GetTempFileName()
try{
  $buf=New-Object byte[] 274432
  foreach($case in @('PMT','Preloader')){
    $f=[IO.File]::Open($file,'Create','Write')
    try{
      $f.SetLength($source.Length)
      if($case -eq 'Preloader'){
        foreach($off in @(0x40000,0x3fe80000)){
          $source.Position=$off
          $f.Position=$off
          $n=$source.Read($buf,0,$buf.Length)
          $f.Write($buf,0,$n)
        }
      }
    }finally{$f.Dispose()}
    $p=$pkg.GetMethod('Open').Invoke($null,@($file))
    try{$pkg.GetMethod('Verify').Invoke($null,@($p));throw 'invalid backup accepted'}
    catch{ if($_.Exception.GetBaseException().Message -notmatch $case){throw}; Write-Output "Rejected invalid $case" }
  }
}finally{$source.Dispose();Remove-Item -LiteralPath $file}
