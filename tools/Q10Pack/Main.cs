using System;
using System.IO;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Reflection;
using Microsoft.Win32;

[assembly: AssemblyTitle("CAT Q10 专属包生成器")]
[assembly: AssemblyProduct("Q10Pack")]
#if P20_LAB91
[assembly: AssemblyFileVersion("91.0.0.0")]
#endif

sealed class MainWindow {
 readonly Window window;
 const string SaveHint="生成的文件将保存到“下载”文件夹。";
 const string FullHint="仅供备份对应的设备使用";
 const string DeltaHint="使用 Download Only，禁止格式化。";
 readonly Button pick,verify,build;
 readonly TextBlock input,checks,pack,state;
 readonly ProgressBar progress;
 readonly ComboBox versions,mode;
 readonly CheckBox experimental;
 bool Reserve=>experimental.IsChecked==true;
 bool Delta=>mode.SelectedIndex==1;
 void ResetReserve(){
  output=null;pack.ToolTip=null;
  pack.Text=FullHint;
  Status(Delta?DeltaHint:Reserve?"已开启实验性坏块处理。":SaveHint);
  Update();
 }
 Project selected;
 bool busy,valid;
 string output;
 T Find<T>(string name) where T:class => (T)window.FindName(name);
 static SolidColorBrush Color(string s)=>(SolidColorBrush)new BrushConverter().ConvertFromString(s);
 void Status(string message,bool error=false){
  state.Text=message;
  state.Foreground=Color(error?"#A73534":"#526D91");
 }
 void Update(){
  int active=Delta?(output==null?3:4):selected==null?1:!valid?2:output==null?3:4;
  Button[] buttons={pick,verify,build};
  for(int i=1;i<=3;i++){
   bool done=active>i;
   Border c=Find<Border>("Circle"+i);
   c.Background=Color(i==active?"#2269DC":done?"#E6F0FF":"#EDF2F9");
   var t=Find<TextBlock>("Num"+i);
   t.Text=done?"✓":i.ToString();
   t.Foreground=Color(i==active?"#FFFFFF":done?"#236BD9":"#6E819C");
   var b=buttons[i-1];
   b.IsEnabled=!busy&&i<=active;
   bool primary=i==Math.Min(active,3);
   b.Background=Color(primary?"#2269DC":"#EDF4FF");
   b.Foreground=Color(primary?"#FFFFFF":"#2064D3");
  }
  pick.Visibility=verify.Visibility=Delta?Visibility.Hidden:Visibility.Visible;
  pick.Content=selected==null?"选择文件":"重新选择";
  verify.Content=valid?"重新校验":"开始校验";
  build.Content=output==null?"生成完整包":"打开文件夹";
  progress.Visibility=busy?Visibility.Visible:Visibility.Collapsed;
  versions.IsEnabled=!busy;
  experimental.IsEnabled=!busy;
  mode.IsEnabled=!busy;window.AllowDrop=!busy&&!Delta;
  if(Reserve&&!busy&&output==null&&valid&&!Delta)pack.Text="将为坏块预留空间";
  if(Delta){
   pick.IsEnabled=verify.IsEnabled=false;
   input.Text="增量包无需选择备份";checks.Text="仅限已重排为 44 分区的设备";
   build.Content=output==null?"生成增量包":"打开文件夹";
   if(!busy&&output==null)pack.Text="刷写将清空原有配置，请先备份";
  }
 }
 void Choose(string path){
  if(busy)return;
  try{
   var p=Package.Open(path);long size=new FileInfo(p.Rom).Length;
   selected=p;output=null;valid=false;
   input.Text=p.Label+"   ·   "+size.ToString("N0")+" 字节";input.ToolTip=p.Rom;
   checks.Text="等待校验";checks.ToolTip=null;
   pack.Text=FullHint;pack.ToolTip=null;
   Status(SaveHint);
   Update();
  }catch(Exception ex){
   selected=null;valid=false;output=null;input.Text="请选择可读取的 ROM 文件";input.ToolTip=null;
   checks.Text="等待选择备份";checks.ToolTip=null;pack.Text=FullHint;pack.ToolTip=null;
   Update();Status(ex.Message,true);
  }
 }
 void Pick(){
  var dlg=new OpenFileDialog{Title="选择完整备份或已有项目",Filter="ROM 备份或 Q10 项目|*.*",Multiselect=false};
  var dir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"SP_Flash_Tool_v6.2124_Win");
  if(Directory.Exists(dir))dlg.InitialDirectory=dir;
  if(dlg.ShowDialog(window)==true)Choose(dlg.FileName);
 }
 async Task Run(bool generate){
  if(busy||(!Delta&&(selected==null||generate&&!valid)))return;
  if(generate&&output!=null){
   try{Process.Start(new ProcessStartInfo(output){UseShellExecute=true});}
   catch(Exception ex){Status(ex.Message,true);}
   return;
  }
  busy=true;progress.Value=0;output=null;
  if(!generate){
   valid=false;checks.Text="正在校验备份…";checks.ToolTip=null;
   pack.Text=FullHint;pack.ToolTip=null;
  }else pack.Text="正在生成专属包…";
  Update();Status(generate?(Delta?"正在准备增量包":"正在复核备份"):"正在校验备份");
  try{
   if(!generate){
    try{await Task.Run(()=>Package.Verify(selected));}
    catch(Package.NvError e){
     if(MessageBox.Show(window,e.Message+"\n\n请勿格式化。可用 SP Flash Tool 单独回读本台设备 nvdata，起始 0x08400000，长度 0x02C00000（44 MiB）。\n\n是否选择单独回读文件？必须来自同一台设备，工具无法确认归属。","Q10 · 需要核对原机数据",MessageBoxButton.YesNo,MessageBoxImage.Warning,MessageBoxResult.No)!=MessageBoxResult.Yes)throw;
     var d=new OpenFileDialog{Title="选择本机单独回读的 nvdata（44 MiB）",Filter="nvdata|*.*"};
     if(d.ShowDialog(window)!=true)throw;
     selected.OwnNv=d.FileName;selected.OwnHash=null;
     try{await Task.Run(()=>Package.Verify(selected));}catch{selected.OwnNv=selected.OwnHash=null;throw;}
    }
    valid=true;
    checks.Text="校验通过 · "+(selected.NewLayout?"44 分区":"46 分区");
    checks.ToolTip="SHA-256   "+selected.Hash;
    pack.Text=selected.NewLayout?FullHint:"分区将从 46 个调整为 44 个";
    Status(selected.OwnNv!=null?"请确认补充的 nvdata 来自本机。":"请先备份配置和个人文件。");
   }else{
    var fw=(Firmware)versions.SelectedItem;
    bool delta=Delta;
#if P20_LAB91
    if(MessageBox.Show(window,ConfirmText(fw,delta),fw.ToString(),MessageBoxButton.YesNo,
        MessageBoxImage.Warning,MessageBoxResult.No)!=MessageBoxResult.Yes){
     pack.Text=FullHint;Status("已取消生成。");return;
    }
#else
    if(fw.P16Power && Firmware.HasDirectPower &&
       MessageBox.Show(window,fw.ProfileNote+"\n\n确认生成"+fw.Name+(delta?"三分区包":"完整包")+"？",fw.ToString(),MessageBoxButton.YesNo,MessageBoxImage.Warning,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
    if(delta&&MessageBox.Show(window,"仅适用于已重排的 44 分区设备。刷写将清空原有 rootfs 配置和记录。"+(fw.Development?"将覆盖 boot_a、boot_b 和 rootfs_a。请先备份。是否生成 "+fw.Name+" 三分区包？":fw.DualLab?"两个启动槽均会覆盖为 "+Firmware.LabName+"，旧 B 槽内核不再保留。请先备份。是否生成 boot_a、boot_b、rootfs_a 三分区包？":fw.Lab6?"Lab6 仅供 P20 A 槽启动设备测试。是否生成仅含 boot_a 和 rootfs_a 的增量包？":"是否生成只含 boot 和 rootfs 的增量包？"),"确认布局",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
#endif
    bool reserve=Reserve;
    output=await Task.Run(()=>reserve?Package.BuildExperimental(selected,fw,delta):Package.Build(selected,fw,delta));
    pack.Text=delta?"已生成 flash-update.xml":"已生成 flash-full.xml";pack.ToolTip=output;
    if(reserve)pack.Text="实验包已生成 · "+(delta?"flash-update.xml":"flash-full.xml")+" · 见 bad-blocks.csv";
    Status("已保存到“下载”文件夹。");
   }
  }catch(Exception ex){
   if(generate){pack.Text=Reserve?"实验包生成失败，详见下方提示":"生成失败，请检查备份和磁盘空间";}
   else checks.Text="未通过校验，请检查备份";
   Status((generate?"生成失败  ":"校验失败  ")+ex.Message,true);
  }finally{busy=false;Update();}
 }
#if P20_LAB91
 static string ConfirmText(Firmware fw,bool delta){
  string power=fw.BatteryOnly?Firmware.BatteryWarning+"。请确认已安装电池。":Firmware.DirectWarning+"。";
  string layout=delta?"\n仅限已重排的 44 分区设备。\n刷写会清空配置和个人文件，请先备份。":"";
  return power+layout+"\n\n继续生成"+(delta?"增量包":"完整包")+"？";
 }
#endif
 public MainWindow(){
  using(var x=Assembly.GetExecutingAssembly().GetManifestResourceStream("Window.xaml"))window=(Window)XamlReader.Load(x);
  using(var icon=Assembly.GetExecutingAssembly().GetManifestResourceStream("Q10Pack.ico")){
   var frames=new IconBitmapDecoder(icon,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad).Frames;
   var frame=frames[0];
   foreach(var candidate in frames)if(candidate.PixelWidth>frame.PixelWidth)frame=candidate;
   window.Icon=frame;
   Find<Image>("Logo").Source=frame;
  }
  pick=Find<Button>("Pick");verify=Find<Button>("Verify");build=Find<Button>("Build");
  input=Find<TextBlock>("InputText");checks=Find<TextBlock>("CheckText");pack=Find<TextBlock>("PackText");
  state=Find<TextBlock>("Status");progress=Find<ProgressBar>("Progress");
  string inputHint=input.Text,checkHint=checks.Text;
  mode=Find<ComboBox>("PackMode");
  experimental=Find<CheckBox>("Experimental");
  experimental.Click+=(s,e)=>ResetReserve();
  mode.SelectionChanged+=(s,e)=>{
   output=null;pack.ToolTip=null;
   input.Text=selected==null?inputHint:selected.Label;
   input.ToolTip=Delta?null:selected?.Rom;checks.ToolTip=Delta||!valid?null:"SHA-256   "+selected.Hash;
   checks.Text=valid?"校验通过":selected==null?checkHint:"等待校验";
   pack.Text=FullHint;
   Status(Delta?DeltaHint:SaveHint);
   Update();
  };
  versions=Find<ComboBox>("Versions");
#if P20_LAB91
  var warning=Find<TextBlock>("Warning");
  warning.Text=Firmware.BatteryWarning;
  warning.Visibility=Visibility.Visible;
#else
  versions.ToolTip="本地版本需保留原更新包目录。";
#endif
  foreach(var fw in Firmware.Choices())versions.Items.Add(fw);
  versions.SelectedIndex=0;
#if !P20_LAB91
  if(Firmware.Latest.Development){
   window.Title="CAT Q10 · P20-"+Firmware.Release+" · 专属包生成器";
#if P20_LAB90
   window.Title+=" · 5V / 9V 直供";
#elif P16_LAB37_COMPAT
   window.Title+=" · 含 Lab37 直供实验";
#endif
   mode.SelectedIndex=0;
  }
  if(Firmware.Latest.Lab6)window.Title="CAT Q10 · P20 PPE Lab6 · 专属包生成器";
  if(Firmware.Latest.DualLab){
   window.Title="CAT Q10 · P20 PPE "+Firmware.LabName+" A+B · 专属包生成器";
   mode.SelectedIndex=1;
  }
#endif
  versions.SelectionChanged+=(s,e)=>{
   if(busy||versions.SelectedIndex<0)return;
   var fw=(Firmware)versions.SelectedItem;output=null;pack.ToolTip=null;
   pack.Text=FullHint;
#if P20_LAB91
   if(fw.DirectUsb)Status(Firmware.DirectWarning+"。"+(Delta?DeltaHint:""),true);
   else Status(Delta?DeltaHint:SaveHint);
#else
   if(fw.ProfileNote.Length>0){
    versions.ToolTip=fw.ProfileNote;
    Status(
        fw.Lab90Direct?(fw.Lab37Power?"严禁接电池。专用充电口尝试申请 9 V，保留充电使能原值。扩展坞限外供 5 V。":"严禁接电池。P16 保留电压保护，不主动申请 9 V。扩展坞限外供 5 V。"):
        Firmware.Early9V&&fw.DirectUsb?"严禁接电池。先检测专用充电口并尝试 9 V 仅供电。扩展坞限外供 5 V。未实测。":
        fw.Lab37Power?"Lab37 无干预直供实验，严禁接电池。USB 网卡需外部供电，尚未实测。":
        fw.DirectUsb?"仅供无电池单板。保留 P16 电源保护，USB 网卡需外部供电，尚未实测。":
        fw.P16Power?"直供电版仅限无电池等特殊需求，有电池请选普通版。此版不支持 OTG。":fw.ProfileNote,fw.P16Power || fw.BatteryOnly);
   }else {versions.ToolTip=fw.Name;Status(fw.Internal?"使用内置的 "+fw.Name+"，生成到下载文件夹":"本地镜像    "+fw.Folder);}
#endif
   Update();
  };
  pick.Click+=(s,e)=>Pick();verify.Click+=async(s,e)=>await Run(false);build.Click+=async(s,e)=>await Run(true);
  window.DragOver+=(s,e)=>{e.Effects=!busy&&e.Data.GetDataPresent(DataFormats.FileDrop)?DragDropEffects.Copy:DragDropEffects.None;e.Handled=true;};
  window.Drop+=(s,e)=>{
   if(e.Data.GetData(DataFormats.FileDrop) is string[] files&&files.Length==1)Choose(files[0]);
   else Status("请一次选择一份备份。",true);
  };
  window.Closing+=(s,e)=>{if(busy){e.Cancel=true;Status("请等待文件处理完成。");}};
  Package.Status=(n,msg)=>window.Dispatcher.Invoke(()=>{progress.Value=n;Status(msg+"    "+n+"%");});
#if P20_LAB91
  Status(SaveHint);
#else
  Status("输出到下载文件夹    ·    使用所选备份的设备数据    ·    不写入设备");
  if(Firmware.Latest.Development)Status("P20-"+Firmware.Edition+" · 请先选择本机完整备份，校验后生成 44 分区完整包");
  if(Firmware.Latest.ProfileNote.Length>0){
   versions.ToolTip=Firmware.Latest.ProfileNote;
   Status("有电池请选普通版。直供电版仅供无电池单板等特殊需求使用。默认关闭 2.4 GHz。");
  }
  if(Firmware.Latest.Lab6)Status("P20 PPE Lab6 实验版 · 含 R4 快充 · 仅生成文件，不写入设备");
  if(Firmware.Latest.DualLab)Status("PPE "+Firmware.LabName+" 双槽版 · 含 PPE 诊断与 R4 快充 · 仅生成文件");
#endif
  Update();
 }
 void Snapshot(string path){
  var root=(FrameworkElement)window.Content;
  int width=(int)window.Width-16,height=(int)window.Height-40;
  root.Measure(new Size(width,height));root.Arrange(new Rect(0,0,width,height));root.UpdateLayout();
  var bitmap=new RenderTargetBitmap(width,height,96,96,PixelFormats.Pbgra32);bitmap.Render(root);
  var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bitmap));
  using(var s=File.Create(path))enc.Save(s);
 }
 [STAThread]static int Main(string[] args){
  bool preview=args.Length==2&&args[0]=="--preview";
  try{
   var app=new Application();
   var view=new MainWindow();
   if(preview)view.Snapshot(args[1]);
   else {
    if(args.Length==1&&File.Exists(args[0]))view.Choose(args[0]);
    app.Run(view.window);
   }
   return 0;
  }catch(Exception ex){
   if(preview)File.WriteAllText(args[1]+".txt",ex.ToString());else MessageBox.Show(ex.Message,"Q10");
   return 1;
  }
 }
}
