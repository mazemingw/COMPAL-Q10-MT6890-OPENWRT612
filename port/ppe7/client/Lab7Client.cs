using System;
using System.IO;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Security;
using System.Net.Sockets;
using System.Text;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Security.Authentication;
using System.Globalization;
using System.Threading.Tasks;

class Lab7Client {
 const string Host="mirrors.tuna.tsinghua.edu.cn";
 const string PathPart="/ubuntu/dists/jammy/main/binary-amd64/Packages.gz";
 const int Max=8388608;
 static StreamWriter log;
 static string filename;
 static string phase="网卡检查";
 class Nic {public int id;public string name;public IPAddress ip; public string kind;}
 static void Say(string s) {
  Console.WriteLine(s);
  if(log!=null)try{log.WriteLine(DateTime.Now.ToString("HH:mm:ss.fff")+"  "+s);}catch(IOException){log.Dispose();log=null;}
 }
 static void OpenLog(){
  var name="Q10-Lab7-"+DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")+".txt";
  foreach(string folder in new[]{AppDomain.CurrentDomain.BaseDirectory,Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),Path.GetTempPath()}){
   try{filename=Path.Combine(folder,name); log=new StreamWriter(new FileStream(filename,FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(true)){AutoFlush=true};return;}catch(Exception){}
  }
  Console.WriteLine("日志无法保存，请保留窗口截图。");
 }
 static List<Nic> Adapters(){
  var a=new List<Nic>();
  foreach(var n in NetworkInterface.GetAllNetworkInterfaces()){
   if(n.OperationalStatus!=OperationalStatus.Up||n.NetworkInterfaceType==NetworkInterfaceType.Loopback||!n.Supports(NetworkInterfaceComponent.IPv4))continue;
   try{
    var p=n.GetIPProperties();
    if(!p.GatewayAddresses.Any(g=>g.Address.ToString()=="192.168.77.1"))continue;
    foreach(var addr in p.UnicastAddresses){
     if(addr.Address.AddressFamily!=AddressFamily.InterNetwork||!addr.Address.ToString().StartsWith("192.168.77.")||addr.Address.ToString()=="192.168.77.1")continue;
     a.Add(new Nic{id=p.GetIPv4Properties().Index,ip=addr.Address,name=n.Name,kind=n.NetworkInterfaceType==NetworkInterfaceType.Wireless80211?"Wi-Fi":"有线 / USB"});
    }
   }catch(NetworkInformationException){}
  }
  return a;
 }
 static Socket Bind(Nic nic,int first){
  var s=new Socket(AddressFamily.InterNetwork,SocketType.Stream,ProtocolType.Tcp);
  try{
   s.ExclusiveAddressUse=true;
   s.SetSocketOption(SocketOptionLevel.IP,(SocketOptionName)31,IPAddress.HostToNetworkOrder(nic.id));
   for(int port=first;port<first+20;port++){
    try{s.Bind(new IPEndPoint(nic.ip,port));return s;}
    catch(SocketException ex){if(ex.SocketErrorCode!=SocketError.AddressAlreadyInUse&&ex.SocketErrorCode!=SocketError.AccessDenied)throw;}
   }
   throw new IOException("本地端口 "+first+"–"+(first+19)+" 均不可用。请稍后再试。");
  }catch{s.Dispose();throw;}
 }
 static string Line(Stream s){
  var b=new StringBuilder();
  while(b.Length<8192){int c=s.ReadByte();if(c<0)throw new EndOfStreamException("HTTP 头提前中断");if(c==10)return b.ToString().TrimEnd((char)13);b.Append((char)c);}
  throw new InvalidDataException("HTTP 头过长");
 }
 static void Copy(Stream s,MemoryStream data,int count){
  if(count<0||data.Length+count>Max)throw new InvalidDataException("下载大小超出限制");
  var buf=new byte[32768];
  while(count>0){int n=s.Read(buf,0,Math.Min(count,buf.Length));if(n<=0)throw new EndOfStreamException("数据提前中断，已接收 "+data.Length+" 字节");data.Write(buf,0,n);count-=n;}
 }
 static string ReadFile(Stream s){
  var status=Line(s);
  if(!status.StartsWith("HTTP/1.")||status.Split(' ').ElementAtOrDefault(1)!="200")throw new IOException("镜像站响应 "+status);
  bool chunk=false;int size=-1;
  for(int i=0;;i++){
   if(i>=128)throw new InvalidDataException("HTTP 头过多");
   string line=Line(s);if(line=="")break;
   int j=line.IndexOf(':');if(j<1)continue;
   var value=line.Substring(j+1).Trim();
   switch(line.Substring(0,j).ToLowerInvariant()){
    case "content-length":size=int.Parse(value,CultureInfo.InvariantCulture);break;
    case "transfer-encoding":chunk=value.Equals("chunked",StringComparison.OrdinalIgnoreCase);break;
   }
  }
  using(var data=new MemoryStream()){
   if(chunk){
    while(true){
     int n=int.Parse(Line(s).Split(';')[0],NumberStyles.HexNumber,CultureInfo.InvariantCulture);
     if(n==0)break;Copy(s,data,n);if(Line(s)!="")throw new IOException("分块传输中断");
    }
   }else Copy(s,data,size);
   if(data.Length<1000000||data.GetBuffer()[0]!=31||data.GetBuffer()[1]!=139)throw new InvalidDataException("未收到预期的 Ubuntu 压缩索引");
   data.Position=0;
   using(var sha=SHA256.Create()){
    string hash=BitConverter.ToString(sha.ComputeHash(data)).Replace("-","");
    Say("收到 "+data.Length+" 字节，SHA-256 "+hash);
    return hash;
   }
  }
 }
 static IPAddress Resolve(){
  phase="解析镜像站";
  var task=Dns.GetHostAddressesAsync(Host);
  if(!task.Wait(8000))throw new TimeoutException("域名解析超时");
  var ip=task.Result.FirstOrDefault(x=>x.AddressFamily==AddressFamily.InterNetwork);
  if(ip==null)throw new IOException("没有 IPv4 地址");
  byte[] b=ip.GetAddressBytes();
  if(b[0]==198&&(b[1]==18||b[1]==19))throw new IOException("DNS 返回代理虚拟地址。请在允许直连的测试电脑上使用 Q10 网络。");
  if(b[0]==127||b[0]==10||(b[0]==192&&b[1]==168)||(b[0]==172&&b[1]>=16&&b[1]<=31)||b[0]==0||b[0]>=224)throw new IOException("镜像站未解析到公网 IPv4 地址");
  return ip;
 }
 static string Download(Nic nic,IPAddress remote,bool test){
  var watch=Stopwatch.StartNew();
  string tag=test?"实验":"对照";
  phase=tag+" · 绑定网卡与端口";
  using(var s=Bind(nic,test?52836:52790)){
   int port=((IPEndPoint)s.LocalEndPoint).Port;
   Say(tag+" · "+nic.kind+" · 本地 TCP "+port+" → "+Host+" 443");
   phase=tag+" · 建立 TCP 连接";
   var ar=s.BeginConnect(remote,443,null,null);
   using(var wait=ar.AsyncWaitHandle)if(!wait.WaitOne(8000))throw new TimeoutException("TCP 连接超时");
   s.EndConnect(ar);
   if(!((IPEndPoint)s.LocalEndPoint).Address.Equals(nic.ip)||((IPEndPoint)s.LocalEndPoint).Port!=port)throw new IOException("实际使用的网卡或端口不符");
   s.ReceiveTimeout=12000;s.SendTimeout=8000;
   using(var timer=new System.Threading.Timer(_=>s.Dispose(),null,30000,System.Threading.Timeout.Infinite))
   using(var stream=new NetworkStream(s,false))
   using(var tls=new SslStream(stream,false)){
    phase=tag+" · HTTPS 握手";
    tls.AuthenticateAsClient(Host,null,SslProtocols.Tls12,false);
    phase=tag+" · 文件接收";
    var request=Encoding.ASCII.GetBytes("GET "+PathPart+" HTTP/1.1\r\nHost: "+Host+"\r\nUser-Agent: Q10Lab7/2.0\r\nConnection: close\r\nAccept-Encoding: identity\r\n\r\n");
    tls.Write(request,0,request.Length);tls.Flush();
    string hash=ReadFile(tls);
    Say(tag+"下载完成，用时 "+watch.Elapsed.TotalSeconds.ToString("F2")+" 秒。");
    return hash;
   }
  }
 }
 static void Proceed(string msg){
  Console.WriteLine(msg+"  按回车继续，输入 Q 退出。");
  string s=Console.ReadLine();
  if(s==null||s.Trim().ToUpperInvariant()=="Q")throw new OperationCanceledException("已取消");
 }
 static int Main(){
  Console.OutputEncoding=new UTF8Encoding(false);
  OpenLog();int code=1;
  try{
   Say("Q10  |  Lab7 USB 与 Wi-Fi 下载校验工具  v2");
   Say("仅发起两次 HTTPS 下载，共约 3.6 MB。无需 SSH 或管理员权限。");
   var nics=Adapters();
   if(nics.Count==0)throw new IOException("未找到网关 192.168.77.1 的 Q10 网卡。请连接 Q10 的 Wi-Fi 或 USB 网卡再试。");
   for(int i=0;i<nics.Count;i++)Console.WriteLine((i+1)+"  "+nics[i].name+"  "+nics[i].kind+"  "+nics[i].ip);
   int choice=1;
   if(nics.Count>1){
    Console.Write("输入本次要测试的网卡编号后回车  ");
    if(!int.TryParse(Console.ReadLine(),out choice)||choice<1||choice>nics.Count)throw new IOException("编号无效");
   }
   var nic=nics[choice-1];
   Say("本轮使用 "+nic.kind+"，接口编号 "+nic.id);
   Proceed("先关闭“网络 → 流量加速”的流量卸载，保持 PPE 暂停。确认网卡后开始对照下载。");
   var remote=Resolve();
   string baseline=Download(nic,remote,false);
   Say("对照完成。若 MED 未到 1000，请先做普通下载。");
   Proceed("现在点“PPE 诊断 → 开始 90 秒测试”，看到阶段 4 且剩余至少 45 秒后立即回到此处。");
   var actual=Download(nic,remote,true);
   if(actual!=baseline)throw new InvalidDataException("两次文件的 SHA-256 不一致，请暂停并导出记录。");
   Say("两次下载内容一致。硬件是否命中请结合网页导出的 JSON 判断。");code=0;
  }catch(Exception ex){
   ex=ex.GetBaseException();
   Say("停止于 "+phase+"。"+ex.Message+(ex is SocketException se?"  WinSock "+se.ErrorCode:""));
  }
  Say("若已开启测试，等 10 秒后点暂停新增绑定并导出 JSON。全部测完后恢复原流量卸载设置。");
  if(log!=null){log.Dispose();Console.WriteLine("记录已保存到 "+filename);}
  if(!Console.IsInputRedirected){Console.WriteLine("按回车关闭窗口。");Console.ReadLine();}
  return code;
 }
}
