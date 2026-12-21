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

sealed class MainWindow {
 readonly Window window;
 readonly Button pick,verify,build;
 readonly TextBlock input,checks,pack,state;
 readonly ProgressBar progress;
 readonly ComboBox versions,mode;
 bool Delta=>mode.SelectedIndex==1;
 Project selected;
 bool busy,valid;
 string output;
 T Find<T>(string name) where T:class => (T)window.FindName(name);
 static SolidColorBrush Color(string s)=>(SolidColorBrush)new BrushConverter().ConvertFromString(s);
 void Status(string message,bool error=false){
  state.Text=message; state.ToolTip=message;
  state.Foreground=Color(error?"#A73534":"#526D91");
 }
 void Update(){
  int active=Delta?(output==null?3:4):selected==null?1:!valid?2:output==null?3:4;
  Button[] buttons={pick,verify,build};
  for(int i=1;i<=3;i++){
   bool done=active>i;
   Border c=Find<Border>("Circle"+i);
   c.Background=Color(i==active?"#448AFF":done?"#E6F0FF":"#EDF2F9");
   var t=Find<TextBlock>("Num"+i);
   t.Text=done?"✓":i.ToString();
   t.Foreground=Color(i==active?"#FFFFFF":done?"#236BD9":"#6E819C");
   var b=buttons[i-1];
   b.IsEnabled=!busy&&i<=active;
   bool primary=i==Math.Min(active,3);
   b.Background=Color(primary?"#448AFF":"#EDF4FF");
   b.Foreground=Color(primary?"#FFFFFF":"#2064D3");
  }
  pick.Content=selected==null?"选择文件":"重新选择";
  verify.Content=valid?"重新校验":"开始校验";
  build.Content=output==null?"生成完整包":"打开文件夹";
  progress.Visibility=busy?Visibility.Visible:Visibility.Collapsed;
  versions.IsEnabled=!busy;
  mode.IsEnabled=!busy;window.AllowDrop=!busy&&!Delta;
  if(Delta){
   pick.IsEnabled=verify.IsEnabled=false;pick.Content=verify.Content="增量模式";
   input.Text="增量包不读取 ROM，也不重排分区";checks.Text="仅限已经完成 44 分区重排的 Q10";
   build.Content=output==null?"生成增量包":"打开文件夹";
   if(!busy&&output==null)pack.Text=((versions.SelectedItem as Firmware)?.DualLab==true||(versions.SelectedItem as Firmware)?.Development==true)?"写入 boot_a、boot_b、rootfs_a，清空配置":"仅替换 boot 和 rootfs，配置会清空";
  }
 }
 void Choose(string path){
  if(busy)return;
  try{
   var p=Package.Open(path);long size=new FileInfo(p.Rom).Length;
   selected=p;output=null;valid=false;
   input.Text=p.Label+"   ·   "+size.ToString("N0")+" 字节";input.ToolTip=p.Rom;
   checks.Text="等待校验";checks.ToolTip=null;
   pack.Text="按 44 分区布局打包，保留原始备份";pack.ToolTip=null;
   Status("保存位置    "+Package.Downloads);
   Update();
  }catch(Exception ex){
   selected=null;valid=false;output=null;input.Text="请选择可读取的 ROM 文件";input.ToolTip=null;
   checks.Text="等待选择备份";checks.ToolTip=null;pack.Text="按 44 分区布局打包，保留原始备份";pack.ToolTip=null;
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
   pack.Text="按 44 分区布局打包，保留原始备份";pack.ToolTip=null;
  }else pack.Text="正在生成专属包…";
  Update();Status(generate?"正在复核备份":"核对文件大小与分区表");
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
    checks.Text="校验通过   ·   "+(selected.NewLayout?"新版 44 分区":"原版 46 分区")+(selected.LoaderBytes==238056?" · ROM_0 兼容引导":" · 标准引导");
    checks.ToolTip="SHA-256   "+selected.Hash;
    pack.Text=selected.NewLayout?"沿用 44 分区布局，替换 boot 和 rootfs":"46 → 44 分区，替换 boot 和 rootfs";
    Status(selected.OwnNv!=null?"已校验补充的 nvdata。请再次确认来自同一台设备。":"适用于所选备份对应的那台 Q10。旧系统配置和用户文件不会迁入新系统。");
   }else{
    var fw=(Firmware)versions.SelectedItem;
    bool delta=Delta;
    if(fw.P16Power && Firmware.HasDirectPower &&
       MessageBox.Show(window,fw.ProfileNote+"\n\n确认生成直供电版"+(delta?"三分区包":"完整包")+"？","直供电版 · 特殊需求",MessageBoxButton.YesNo,MessageBoxImage.Warning,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
    if(delta&&MessageBox.Show(window,"仅适用于已重排的 44 分区设备。刷写将清空原有 rootfs 配置和记录。"+(fw.Development?"将覆盖 boot_a、boot_b 和 rootfs_a。请先备份。是否生成 "+fw.Name+" 三分区包？":fw.DualLab?"两个启动槽均会覆盖为 "+Firmware.LabName+"，旧 B 槽内核不再保留。请先备份。是否生成 boot_a、boot_b、rootfs_a 三分区包？":fw.Lab6?"Lab6 仅供 P20 A 槽启动设备测试。是否生成仅含 boot_a 和 rootfs_a 的增量包？":"是否生成只含 boot 和 rootfs 的增量包？"),"确认布局",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
    output=await Task.Run(()=>Package.Build(selected,fw,delta));
    pack.Text=delta?"已生成 · flash-update.xml · "+(fw.Lab6?"2":"3")+" 个分区":"已生成   ·   flash-full.xml   ·   44 个分区";pack.ToolTip=output;
    Status("保存至    "+output);
   }
  }catch(Exception ex){
   if(generate){pack.Text="生成失败，请检查备份和磁盘空间";}
   else checks.Text="未通过校验，请检查备份";
   Status((generate?"生成失败  ":"校验失败  ")+ex.Message,true);
  }finally{busy=false;Update();}
 }
 public MainWindow(){
  using(var x=Assembly.GetExecutingAssembly().GetManifestResourceStream("Window.xaml"))window=(Window)XamlReader.Load(x);
  pick=Find<Button>("Pick");verify=Find<Button>("Verify");build=Find<Button>("Build");
  input=Find<TextBlock>("InputText");checks=Find<TextBlock>("CheckText");pack=Find<TextBlock>("PackText");
  state=Find<TextBlock>("Status");progress=Find<ProgressBar>("Progress");
  mode=Find<ComboBox>("PackMode");
  mode.SelectionChanged+=(s,e)=>{
   output=null;pack.ToolTip=null;
   input.Text=selected==null?"拖入完整 ROM 文件，或点击右侧按钮":selected.Label;
   checks.Text=valid?"校验通过":selected==null?"等待选择备份":"等待校验";
   pack.Text="按 44 分区布局打包，保留原始备份";
   Status(Delta?"已重排设备专用，使用 Download Only，禁止格式化。":"全量包使用所选备份的设备数据。");
   Update();
  };
  versions=Find<ComboBox>("Versions");
  foreach(var fw in Firmware.Choices())versions.Items.Add(fw);
  versions.SelectedIndex=0;
  if(Firmware.Latest.Development){
   window.Title="CAT Q10 · P20-"+Firmware.Edition+" · 专属包生成器";
   mode.SelectedIndex=0;
  }
  if(Firmware.Latest.Lab6)window.Title="CAT Q10 · P20 PPE Lab6 · 专属包生成器";
  if(Firmware.Latest.DualLab){
   window.Title="CAT Q10 · P20 PPE "+Firmware.LabName+" A+B · 专属包生成器";
   mode.SelectedIndex=1;
  }
  versions.SelectionChanged+=(s,e)=>{
   if(busy||versions.SelectedIndex<0)return;
   var fw=(Firmware)versions.SelectedItem;output=null;pack.ToolTip=null;
   pack.Text=valid?"将注入 "+fw.Name+" · 44 分区":"按 44 分区布局打包，保留原始备份";
   if(fw.ProfileNote.Length>0){
    versions.ToolTip=fw.ProfileNote;
    Status(fw.P16Power?"直供电版仅限无电池等特殊需求，有电池请选普通版。此版不支持 OTG。":fw.ProfileNote,fw.P16Power);
   }else {versions.ToolTip=fw.Name;Status(fw.Internal?"使用内置的 "+fw.Name+"，生成到下载文件夹":"本地镜像    "+fw.Folder);}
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
  Status("输出到下载文件夹    ·    使用所选备份的设备数据    ·    不写入设备");
  if(Firmware.Latest.Development)Status("P20-"+Firmware.Edition+" · 请先选择本机完整备份，校验后生成 44 分区完整包");
  if(Firmware.Latest.ProfileNote.Length>0){
   versions.ToolTip=Firmware.Latest.ProfileNote;
   Status("有电池请选普通版。直供电版仅供无电池单板等特殊需求使用。两版默认关闭 2.4 GHz。");
  }
  if(Firmware.Latest.Lab6)Status("P20 PPE Lab6 实验版 · 含 R4 快充 · 仅生成文件，不写入设备");
  if(Firmware.Latest.DualLab)Status("PPE "+Firmware.LabName+" 双槽版 · 含 PPE 诊断与 R4 快充 · 仅生成文件");
  Update();
 }
 void Snapshot(string path){
  var root=(FrameworkElement)window.Content;
  root.Measure(new Size(686,510));root.Arrange(new Rect(0,0,686,510));root.UpdateLayout();
  var bitmap=new RenderTargetBitmap(686,510,96,96,PixelFormats.Pbgra32);bitmap.Render(root);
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
