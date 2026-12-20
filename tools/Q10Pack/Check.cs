using System;
using System.IO;
using System.Linq;
class Check {
 static void Main(string[] args){
  if(args.Length>0&&args[0]=="update"){Console.WriteLine(Package.Build(null,Firmware.Latest,true));return;}
  string dir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"SP_Flash_Tool_v6.2124_Win");
  var p=Package.Open(Path.Combine(dir,"ROM_0"));Package.Verify(p);
  if(p.NewLayout)throw new Exception("ROM0");
  var q=Package.Open(Path.Combine(dir,"ROM_1"));Package.Verify(q);
  if(!q.NewLayout)throw new Exception("ROM1");
  Console.WriteLine("Both layouts OK");
  if(args.Length==1&&args[0]=="both-full"){
   Console.WriteLine(Package.Build(p,Firmware.Latest,false));
   Console.WriteLine(Package.Build(q,Firmware.Latest,false));
   return;
  }
  try{Package.Verify(Package.Open("Check.cs"));throw new Exception("size");}catch(InvalidDataException e){Console.WriteLine(e.Message);}
  if(!Directory.Exists(@"C:\Q10Projects"))Console.WriteLine("No legacy projects");else {
  var old=Package.Open(Directory.GetFiles(@"C:\Q10Projects","project.q10",SearchOption.AllDirectories).First());
  Package.Verify(old);Console.WriteLine("Legacy project OK");}
  var available=Firmware.Choices().ToArray();
  Console.WriteLine(string.Join(", ",available.Select(x=>x.Name)));
  var fw=args.Length==0?Firmware.Latest:available.Single(x=>x.Id==args[0]);
  Console.WriteLine(Package.Build(args.Length>0?q:p,fw));
 }
}

