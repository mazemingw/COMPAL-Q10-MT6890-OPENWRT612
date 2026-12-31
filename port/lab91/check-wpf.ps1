$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
Add-Type -AssemblyName PresentationFramework
$app=[Reflection.Assembly]::LoadFile((Resolve-Path 'out/q10pack/Q10Pack-P20-Lab91-Direct37-Dock.exe').Path)
$ty=$app.GetType('MainWindow',$true)
$main=[Activator]::CreateInstance($ty)
$flags=[Reflection.BindingFlags]'NonPublic,Instance'
$versions=$ty.GetField('versions',$flags).GetValue($main)
$state=$ty.GetField('state',$flags).GetValue($main)
$window=$ty.GetField('window',$flags).GetValue($main)
$warn=$window.FindName('Warning')
$mode=$window.FindName('PackMode')
$logo=$window.FindName('Logo')
$confirm=$ty.GetMethod('ConfirmText',[Reflection.BindingFlags]'NonPublic,Static')
$engineering='官方|023\.040|5\.4|4\.19|P16|Lab37|Linux|937 MHz|CHG_EN'
if($versions.SelectedIndex -ne 0 -or $versions.SelectedItem.DirectUsb -or $versions.Items.Count -ne 3){throw 'unexpected default'}
if(!$window.Icon -or $logo.Source.PixelWidth -lt 128 -or $logo.Source -ne $window.Icon){throw 'missing or undersized logo'}
function Save-Preview([string]$name){
 $png=Join-Path $PWD "out/lab91/preview$name.png"
 $ty.GetMethod('Snapshot',$flags).Invoke($main,@([string]$png))
 if($warn.Visibility -ne 'Visible' -or $warn.ActualHeight -le 0 -or $warn.Text -cne '无电池用户禁止刷普通版'){throw 'missing persistent warning'}
 $texts=@($window.Title,$versions.Text,$versions.ToolTip,$warn.Text)
 foreach($field in 'InputText','CheckText','PackText','Status'){
  $label=$window.FindName($field)
  if($label.TextWrapping -ne 'Wrap' -or $label.TextTrimming -ne 'None'){throw "$field not wrapping"}
  $texts+=$label.Text
 }
 if(($texts -join ' ') -match $engineering){throw 'engineering details in interface'}
}
foreach($idx in 0,1,2,0) {
 $versions.SelectedIndex=$idx
 $fw=$versions.SelectedItem
 if($fw.DirectUsb -ne ($idx -ne 0) -or $fw.Lab37Power -ne ($idx -eq 1)){throw 'choice failure'}
 $expected=if($idx -eq 0){'无电池用户禁止刷普通版'}else{'直供电版严禁接电池'}
 if(!$fw.ProfileNote.Contains($expected) -or $fw.ProfileNote -match $engineering){throw 'incorrect package note'}
 if($idx -gt 0 -and !$state.Text.Contains($expected)){throw 'missing direct warning'}
 if($idx -eq 0 -and !$fw.BatteryOnly){throw 'missing battery requirement'}
 if($fw.ToString() -cne @('普通版（仅限有电池）','9V直供电（无电池、电容版）','5V直供电（无电池、电容版）')[$idx]){throw 'incorrect label'}
 foreach($delta in $false,$true){
  $text=$confirm.Invoke($null,@($fw.PSObject.BaseObject,$delta))
  if(!$text.Contains($expected) -or $text -match $engineering -or !$text.Contains([char]10)){throw 'incorrect confirmation'}
  if($delta -and $text -notmatch '44 分区.*\n.*清空.*备份'){throw 'missing overwrite confirmation'}
 }
 Save-Preview $idx
 Write-Output ('PASS '+$fw.ToString()+' · '+$expected)
}
$window.Width=$window.MinWidth
$window.Height=$window.MinHeight
$mode.SelectedIndex=1
$versions.SelectedIndex=1
Save-Preview 'Delta'
if(!$window.FindName('Build').IsEnabled -or $window.FindName('Pick').IsEnabled -or !$state.Text.Contains('禁止格式化')){throw 'delta controls'}
$mode.SelectedIndex=0
$inputText=$window.FindName('InputText')
$inputText.Text='Q10_20261231_'+('设备备份文件_'*6)+'ROM_0.bin'
$state.Text='已保存到 C:\Users\ExampleUser01\Downloads\Q10_P20_Lab91_DirectPower37_Update_20000101_000000_0000'
Save-Preview 'Wrap'
foreach($label in $inputText,$state){
 if($label.ActualHeight -lt 2*$label.FontSize -or $label.ActualWidth -gt $label.Parent.ViewportWidth+1 -or $label.Parent.ScrollableHeight -gt 0){throw "wrapped text clipped $($label.Name)"}
}
$state.Text='读取失败。'+('很长的路径\'*45)+'ROM_0.bin'
Save-Preview 'Long'
if($state.Parent.ScrollableHeight -le 0 -or $state.Parent.ScrollableWidth -gt 0){throw 'long errors not scrollable'}
