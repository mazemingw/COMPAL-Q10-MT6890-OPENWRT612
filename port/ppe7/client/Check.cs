using System;
using System.Text;
using System.Linq;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Net.NetworkInformation;
using System.Reflection;
class TestLab7 {
 static Type client=Assembly.LoadFrom("Q10-Lab7-Test-v2.exe").GetType("Lab7Client");
 static object Call(string s,params object[] a){return client.GetMethod(s,BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,a);}
 static void Main(){
  var t=client.GetNestedType("Nic",BindingFlags.NonPublic);
  var nic=Activator.CreateInstance(t);
  int ix=NetworkInterface.LoopbackInterfaceIndex;
  t.GetField("id").SetValue(nic,ix);
  t.GetField("ip").SetValue(nic,IPAddress.Loopback);
  Console.WriteLine("loopback "+ix);
  foreach(var start in new[]{52790,52836}){
   var server=new TcpListener(IPAddress.Loopback,0); server.Start();
   using(var bound=(Socket)Call("Bind",nic,start))
   using(var b=(Socket)Call("Bind",nic,start)){
    b.Connect(server.LocalEndpoint);
    using(var peer=server.AcceptSocket()){
     int remote=((IPEndPoint)peer.RemoteEndPoint).Port;
     if(remote<start||remote>=start+20||remote==((IPEndPoint)bound.LocalEndPoint).Port)throw new Exception("bad port");
     Console.WriteLine("verified client port and occupied-port fallback "+remote);
    }
   }
   server.Stop();
  }
  byte[] body=new byte[1200000];body[0]=31;body[1]=139;
  string expected=null;
  foreach(bool chunk in new[]{false,true}){
   var ms=new MemoryStream(); Action<string> put=x=>{var b=Encoding.ASCII.GetBytes(x);ms.Write(b,0,b.Length);};
   put("HTTP/1.1 200 OK\r\n"+(chunk?"Transfer-Encoding: chunked":"Content-Length: "+body.Length)+"\r\n\r\n");
   if(chunk)put(body.Length.ToString("x")+"\r\n"); ms.Write(body,0,body.Length);
   if(chunk)put("\r\n0\r\n\r\n");ms.Position=0;
   var sum=(string)Call("ReadFile",ms);
   if(expected!=null && expected!=sum)throw new Exception("mismatch");
   expected=sum;
  }
  foreach(var err in new[]{"HTTP/1.1 302 Found\r\n","HTTP/1.1 200 OK\r\nContent-Length: 8000\r\n\r\nabc","HTTP/1.1 200 OK\r\nContent-Length: 90000000\r\n\r\n"}){
   try{Call("ReadFile",new MemoryStream(Encoding.ASCII.GetBytes(err)));throw new Exception("accepted bad response");}catch(TargetInvocationException ex){Console.WriteLine("rejected "+ex.InnerException.GetType().Name);}
  }
  Console.WriteLine("PASS");
 }
}
