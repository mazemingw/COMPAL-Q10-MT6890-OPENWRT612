using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Xml.Linq;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Text.RegularExpressions;

sealed class Part {
    public string Name;
    public long Start, Size;
    public static Part[] List(string data) => data.Split(';').Select(row=>{
        string[] x=row.Split(',');
        return new Part{Name=x[0],Start=long.Parse(x[1]),Size=long.Parse(x[2])};
    }).ToArray();
}
sealed class Project {
    public string Rom, Hash, OwnNv, OwnHash;
    public string Label => Path.GetFileName(Rom);
    public bool NewLayout;
    public int LoaderBytes;
    public string LoaderHash;
}
static partial class Package {
#if P20_LAB91
    static string UpdateInstructions(Firmware fw,string output) =>
        fw.Name+"\r\n仅限已重排为 44 分区的 Q10。请先备份配置和个人文件，刷写后将清空。\r\n"+
        "使用 Download Only，禁止格式化。仅写入 boot_a、boot_b、rootfs_a。\r\n"+
        "不要移动目录。请加载以下文件\r\n"+Path.Combine(output,"flash-update.xml")+"\r\n";
#endif
    public static string Downloads {
        get {
#if Q10TEST
            return Path.Combine(Path.GetTempPath(),"Q10PackTest");
#else
            string folder = Microsoft.Win32.Registry.GetValue(
                @"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
                "{374DE290-123F-4565-9164-39C4925E467B}",null) as string;
            return Path.GetFullPath(String.IsNullOrEmpty(folder) ?
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"Downloads") :
                Environment.ExpandEnvironmentVariables(folder));
#endif
        }
    }
    const int LoaderSize=244280;
    // Exact MT6890 ROM_0 variant. Never infer trust from a length or header.
    const int AlternateSize=238056;
    const string AlternateHash="6700f546bf4cd2a39ff6a96d013af0ca7e0faea7815653237e6f3f9b0822be09";
    public const long Length=0x3fefffff;
    public const string Entry="flash-full.xml";
    static readonly Part[] Old=Part.List(Data.Factory), Current=Part.List(Data.Current);
    public static Action<int,string> Status=(n,s)=>{};
    static void Check(bool ok,string message) { if(!ok) throw new InvalidDataException(message); }
    static void CheckSize(long n) => Check(n==Length,$"备份长度不符，实际 {n:N0} 字节。请按 NAND-WHOLE、长度 0x3FEFFFFF 重新回读，应为 1,072,693,247 字节。");
    static string Hex(byte[] b)=>BitConverter.ToString(b).Replace("-","").ToLowerInvariant();
    static string Sha(string path){
        using(var s=File.OpenRead(path))using(var h=SHA256.Create())return Hex(h.ComputeHash(s));
    }
    static string StreamPart(Stream s,long offset,long count,string dest=null,int from=0,int to=0,string title=""){
        s.Position=offset;
        byte[] buf=new byte[1024*1024];
        using(var h=SHA256.Create())
        using(var o=dest==null?null:new FileStream(dest,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            int last=-1;
            for(long n=0;n<count;){
                int r=s.Read(buf,0,(int)Math.Min(buf.Length,count-n));
                Check(r>0,"备份被截断。");
                o?.Write(buf,0,r);h.TransformBlock(buf,0,r,null,0);n+=r;
                int progress=from+(int)((to-from)*n/count);
                if(to>from && progress!=last){last=progress;Status(progress,title);}
            }
            h.TransformFinalBlock(buf,0,0);
            return Hex(h.Hash);
        }
    }
    static Stream Resource(string name){
        var stream=typeof(Package).Assembly.GetManifestResourceStream(name);
        Check(stream!=null,"缺少内置组件 "+name);
        return stream;
    }
    static XDocument Template(string name){
        using(var s=Resource(name))return XDocument.Load(s);
    }
    static void Export(string key,string path){
        string name=Path.GetFileName(key);
        using(var data=Resource(name))
        using(var src=new System.IO.Compression.GZipStream(data,System.IO.Compression.CompressionMode.Decompress))
        using(var dst=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))src.CopyTo(dst);
        Check(Sha(path)==Data.Files[key],"内置文件校验失败 "+name);
    }
    public static void ValidateHome(string path) {
        Check(Regex.IsMatch(path,@"^[a-zA-Z]:\\[a-zA-Z0-9_\-\\]+$")&&path.Length<138,"SP Flash Tool 需要较短的英文目录。仅可使用本地盘符、英文字母、数字、下划线和短横线。");
    }
    static void Space(string path,long bytes) {
        ValidateHome(path);
        Check(new DriveInfo(Path.GetPathRoot(path)).AvailableFreeSpace>bytes,"磁盘空间不足。请在下载文件夹所在磁盘预留至少 800 MB。");
    }
    public static Project Open(string path){
        path=Path.GetFullPath(path);
        if(!String.Equals(Path.GetExtension(path),".q10",StringComparison.OrdinalIgnoreCase))
            return new Project{Rom=path};
        Check(new FileInfo(path).Length<16384,"项目文件过大，请直接选择备份文件。");
        var x=XElement.Load(path);
        string hash=(string)x.Element("sha256");
        Check(x.Name=="Q10Project"&&(string)x.Attribute("format")=="1"&&Regex.IsMatch(hash??"","^[a-f0-9]{64}$"),"项目文件无效。");
        return new Project{Rom=Path.Combine(Path.GetDirectoryName(path),"backup.rom"),Hash=hash};
    }
    static bool Match(byte[] b,Part[] table){
        for(int i=0;i<table.Length;i++){
            int a=8+i*96;
            if(!b.Skip(a).Take(96).SequenceEqual(b.Skip(a+0x40000).Take(96)))return false;
            if(Encoding.ASCII.GetString(b,a,64).Split('\0')[0]!=table[i].Name ||
               BitConverter.ToInt64(b,a+64)!=table[i].Size || BitConverter.ToInt64(b,a+80)!=table[i].Start)return false;
        }
        return true;
    }
    static uint BE(byte[] b,int o)=>(uint)(b[o]<<24|b[o+1]<<16|b[o+2]<<8|b[o+3]);
    static bool Crc(byte[] b,int o,int len){
        uint c=0xffffffffu;
        for(int j=o;j<o+len;j++){
            c^=b[j];
            for(int k=0;k<8;k++)c=(c>>1)^((c&1)==0?0u:0xedb88320u);
        }
        return c==BE(b,o+len);
    }
    static string NvProblem(Stream f,long start){
        int ec=0,vid=0,empty=0,vt=0,geometry=0;
        var ids=new HashSet<int>();var sb=new HashSet<int>();
        byte[] block=new byte[0x40000];
        f.Position=start;
        for(int i=0;i<176;i++){
            int read=0;
            while(read<block.Length){int got=f.Read(block,read,block.Length-read);Check(got>0,"nvdata 截断");read+=got;}
            if(block[0]==255||block[0]==0){
                int j=1;while(j<block.Length&&block[j]==block[0])j++;
                if(j==block.Length){empty++;continue;}
            }
            if(BE(block,0)==0x55424923&&block[4]==1&&Crc(block,0,60)){
                if(BE(block,16)==4096&&BE(block,20)==8192)ec++;else geometry++;
            }
            if(BE(block,4096)!=0x55424921||block[4100]!=1||!Crc(block,4096,60))continue;
            vid++;
            int id=(int)BE(block,4104);
            if(id==0x7fffefff){
                for(int k=0;k<128;k++){
                    int off=8192+172*k;
                    if(block[off+14]==0&&block[off+15]==6&&Encoding.ASCII.GetString(block,off+16,6)=="nvdata"&&Crc(block,off,168)){ids.Add(k);vt++;}
                }
            }else if(BE(block,4108)==0&&BE(block,8192)==0x31181006&&block[8212]==6)sb.Add(id);
        }
        if(ec>0&&geometry==0&&ids.Count==1&&ids.Overlaps(sb))return null;
        return $"nvdata 结构异常  EC={ec} VID={vid} 卷表={vt} 超级块={sb.Count} 空块={empty}/176 异型={geometry}";
    }
    public sealed class NvError:IOException{public NvError(string detail):base(detail){}}
    static string OwnData(Project p,string dest=null){
        using(var a=File.OpenRead(p.OwnNv)){
            Check(a.Length==0x02c00000,"单独回读的 nvdata 必须是 44 MiB。");
            var why=NvProblem(a,0);Check(why==null,why);
            var sha=StreamPart(a,0,a.Length,dest);Check(p.OwnHash==null||sha==p.OwnHash,"补充回读文件已改变，请重新选择。");
            return p.OwnHash=sha;
        }
    }
    static Part[] Inspect(FileStream f,Project p,int end){
        CheckSize(f.Length);
        f.Position=0x3fe80000;
        var b=new BinaryReader(f).ReadBytes(0x43000);
        Check(b.Length==0x43000&&BitConverter.ToUInt32(b,0)==0x50547633&&BitConverter.ToUInt32(b,0x40000)==0x4d505433,"主或副 PMT 标记不符。请核对 NAND-WHOLE 从 0 开始回读，长度 0x3FEFFFFF。请勿用拆包文件拼接替代。");
        p.NewLayout=Match(b,Current);
        Check(p.NewLayout||Match(b,Old),"主、副分区表不一致，或布局不属于这两版 Q10。");
        var parts=p.NewLayout?Current:Old;
        p.LoaderBytes=LoaderSize;
        p.LoaderHash=Data.Files["Assets/preloader.bin"];
        if(StreamPart(f,parts[0].Start+0x40000,LoaderSize)!=p.LoaderHash){
            Check(StreamPart(f,parts[0].Start+0x40000,AlternateSize)==AlternateHash,
                "未识别的 Preloader。支持原厂版和已核对的 ROM_0 版本，请勿混用其他机器的备份。");
            p.LoaderBytes=AlternateSize;
            p.LoaderHash=AlternateHash;
        }
        foreach(var item in parts.Take(2))
            Check(StreamPart(f,item.Start+0x40000,p.LoaderBytes)==p.LoaderHash,"两个 Preloader 副本不一致，请重新回读。");
        // Validate structure only. Calibration and NV content belong to the target.
        var err=NvProblem(f,parts.Single(x=>x.Name=="nvdata").Start);
        if(err!=null){if(p.OwnNv==null)throw new NvError(err);OwnData(p);}
        else Check(p.OwnNv==null,"备份内容已变，请重新选择。");
        foreach(var part in parts.Where(x=>x.Name=="protect")){
            int valid=0;
            var ec=new byte[24];
            for(long off=0;off<part.Size&&valid<2;off+=0x40000){
                f.Position=part.Start+off;
                if(f.Read(ec,0,24)==24&&Encoding.ASCII.GetString(ec,0,4)=="UBI#"&&ec[4]==1&&
                   BitConverter.ToUInt32(ec,16)==0x100000&&BitConverter.ToUInt32(ec,20)==0x200000)valid++;
            }
            Check(valid==2,part.Name+" 分区缺少有效的 Q10 UBI 头。请改用目标设备的原始备份。");
        }
        string hash=StreamPart(f,0,Length,null,1,end,"计算备份 SHA-256");
        Check(p.Hash==null||hash==p.Hash,"备份与校验时的 SHA-256 不符，请重新选择备份。");
        p.Hash=hash;
        return parts;
    }
    public static void Verify(Project p){
        using(var f=File.OpenRead(p.Rom))Inspect(f,p,99);
        Status(100,"校验通过");
    }
    static long Number(XElement part,string key)=>Convert.ToInt64(part.Element(key).Value,16);
    static void ValidateMap(XElement[] nodes){
        Check(nodes.Length==45,"分区数错误");
        long pos=0;
        for(int i=0;i<44;i++){
            var x=nodes[i];var p=Current[i];
            Check((string)x.Attribute("name")=="SYS"+i&&(string)x.Element("partition_name")==p.Name&&pos==p.Start&&
                Number(x,"physical_start_addr")==pos&&Number(x,"linear_start_addr")==pos&&Number(x,"partition_size")==p.Size&&
                p.Size%0x40000==0&&(string)x.Element("is_download")=="true","分区布局不匹配 "+p.Name);
            pos+=p.Size;
        }
        var last=nodes[44];
        Check(pos==0x3fe80000&&(string)last.Element("partition_name")=="pmt"&&(string)last.Element("is_download")=="false"&&
            (string)last.Element("operation_type")=="RESERVED"&&Number(last,"physical_start_addr")==0xffff0004&&Number(last,"partition_size")==0x80000,"PMT 保留项异常");
    }
    public static string Build(Project p,Firmware fw=null,bool update=false)=>BuildCore(p,fw,update,false);
    public static string BuildExperimental(Project p,Firmware fw,bool update)=>BuildCore(p,fw,update,true);
    static string BuildCore(Project p,Firmware fw,bool update,bool reserve){
        fw=fw??Firmware.Latest;
        Check(update||p.Hash!=null,"请先校验备份。");
        string home=Downloads;Space(home,update?220000000:800000000);Directory.CreateDirectory(home);
        string output=Path.Combine(home,"Q10_P"+fw.Id+(fw.Development?"_"+fw.Variant:fw.DualLab?"_PPE_"+Firmware.LabName+"_AB":fw.Lab6?"_PPE_Lab6":"")+(update?"_Update_":"_Full_")+DateTime.Now.ToString("yyyyMMdd_HHmmss")+"_"+Guid.NewGuid().ToString("N").Substring(0,4));
        if(reserve)output+="_BB128";
        string tmp=output+"_pending";
        Check(!Directory.Exists(tmp)&&!Directory.Exists(output),"输出目录冲突，请重试。");
        Directory.CreateDirectory(Path.Combine(tmp,"images"));
        try{
            var files=new SortedDictionary<string,string>();
            Action<string,string> copy=(src,name)=>{
                if(!files.ContainsKey(name)){
                    string path=Path.Combine(tmp,name),local=fw.ExternalPath(src);
                    if(local==null)Export(fw.EmbeddedAsset(src),path);
                    else{
                        Check(File.Exists(local)&&new FileInfo(local).Length<=(src=="Assets/boot.img"?0x2000000:0x1de00000),fw.Name+" 镜像大小异常或不存在。");
                        File.Copy(local,path);
                        Check(Sha(path)==fw.Hash(src),fw.Name+" 镜像校验失败，请恢复原版 boot 和 rootfs。");
                    }
                    files.Add(name,fw.Hash(src));
                }
            };
            var report=new StringBuilder("index,partition,old_offset,new_offset,capacity,source,bytes,sha256\r\n");
            var xml=Template("layout.xml");
            var nodes=xml.Root.Element("storage_type").Elements("partition_index").ToArray();
            ValidateMap(nodes);
            if(update){
                var updateEntry=Template("entry.xml");
                const string agent="DA_Q10_FULL_RECOVERY.bin";
                var targets=new Dictionary<string,string>{{"boot_a",@"images\boot.img"},{"boot_b",@"images\boot.img"},{"rootfs_a",@"images\rootfs.ubi"}};
                if(fw.Lab6)targets.Remove("boot_b");
                copy("Assets/"+agent,agent);copy("Assets/flash.xsd","flash.xsd");
                copy("Assets/boot.img",@"images\boot.img");
                copy("Assets/rootfs.ubi",@"images\rootfs.ubi");
                foreach(var node in nodes.Take(44)){
                    string key=node.Element("partition_name").Value;
                    bool active=targets.TryGetValue(key,out string fn);
                    node.Element("file_name").Value=active?fn:"NONE";
                    node.Element("is_download").Value=active?"true":"false";
                    if(active)Check(new FileInfo(Path.Combine(tmp,fn)).Length<=Number(node,"partition_size"),key+" 超出分区");
                }
                Status(72,"核对增量分区");
                xml.Save(Path.Combine(tmp,"scatter-update.xml"));
                updateEntry.Root.Element("dagent").Value=Path.Combine(output,agent);
                updateEntry.Root.Element("scatter").Value=Path.Combine(output,"scatter-update.xml");
                updateEntry.Save(Path.Combine(tmp,"flash-update.xml"));
                var verify=XElement.Load(Path.Combine(tmp,"scatter-update.xml")).Element("storage_type").Elements("partition_index").ToArray();
                var activeParts=verify.Where(x=>(string)x.Element("is_download")=="true").ToArray();
                Check(verify.Length==45&&activeParts.Length==(fw.Lab6?2:3)&&targets.All(t=>activeParts.Any(x=>(string)x.Element("partition_name")==t.Key&&(string)x.Element("file_name")==t.Value)),"增量分区不匹配");
#if P20_LAB91
                File.WriteAllText(Path.Combine(tmp,"README.txt"),UpdateInstructions(fw,output),Encoding.UTF8);
#else
                File.WriteAllText(Path.Combine(tmp,"README.txt"),fw.Name+" · 仅限已重排的 44 分区 Q10。不要格式化。仅 Download Only，加载 "+Path.Combine(output,"flash-update.xml")+(fw.Lab6?"。仅供 P20 A 槽启动的本机测试。只写 boot_a 和 rootfs_a，保留 boot_b。内含 R4 快充和 PPE 诊断，硬件绑定默认关闭。尚未上板。":"。只写 boot_a、boot_b、rootfs_a。")+"根分区配置及个人文件将清空，请提前备份。不要移动目录。",Encoding.UTF8);
#endif
                if(fw.DualLab)File.AppendAllText(Path.Combine(tmp,"README.txt"),"\r\n双槽均写入同一个 "+Firmware.LabName+" 内核，原 B 槽会被覆盖。rootfs_a 包含 R4 快充与 PPE 诊断。请在刷机电脑运行生成器。升级后进入系统 → PPE 诊断，按 Ctrl+F5 刷新。硬件绑定默认关闭。",Encoding.UTF8);
                if(fw.ProfileNote.Length>0)File.AppendAllText(Path.Combine(tmp,"README.txt"),"\r\n"+fw.ProfileNote+"\r\n",Encoding.UTF8);
            foreach(var file in new[]{"flash-update.xml","scatter-update.xml","README.txt"})files.Add(file,Sha(Path.Combine(tmp,file)));
                foreach(var item in files)Check(Sha(Path.Combine(tmp,item.Key))==item.Value,"增量镜像校验失败 "+item.Key);
                File.WriteAllLines(Path.Combine(tmp,"SHA256SUMS"),files.Select(x=>x.Value+"  "+x.Key.Replace('\\','/')),Encoding.ASCII);
                if(reserve)ApplyReserve(tmp,nodes,files,true);
                Status(100,"增量包校验通过");Directory.Move(tmp,output);return output;
            }
            using(var f=File.OpenRead(p.Rom)){
                var parts=Inspect(f,p,24).ToDictionary(t=>t.Name);
                for(int i=0;i<44;i++){
                    var d=Current[i];var src=parts[d.Name];var node=nodes[i];
                    Status(25+i,"生成 "+(i+1)+" / 44     "+d.Name);
                    string name=@"images\"+d.Name+".img",source="ROM";
                    if(i<2){
                        name=@"images\preloader.bin";source="ROM-SV5";
                        if(i==0)files.Add(name,StreamPart(f,src.Start+0x40000,p.LoaderBytes,Path.Combine(tmp,name)));
                        Check(files[name]==p.LoaderHash,"引导文件校验失败");
                    }else if(d.Name=="nvdata"&&p.OwnNv!=null){
                        source="DEVICE-READBACK";files.Add(name,OwnData(p,Path.Combine(tmp,name)));
                    }else if(fw.Lab6&&d.Name=="boot_b"){
                        name=@"images\boot-p20.img";source="P20";copy("Assets/boot-p20.img",name);
                    }else if(d.Name=="boot_a"||d.Name=="boot_b"){
                        name=@"images\boot.img";source=fw.Name;copy("Assets/boot.img",name);
                    }else if(d.Name=="rootfs_a"){
                        name=@"images\rootfs.ubi";source=fw.Name;copy("Assets/rootfs.ubi",name);
                    }else{
                        Check(src.Size==d.Size,"分区尺寸冲突 "+d.Name);
                        files.Add(name,StreamPart(f,src.Start,src.Size,Path.Combine(tmp,name)));
                    }
                    long size=new FileInfo(Path.Combine(tmp,name)).Length;
                    Check(size>0&&size<=d.Size,"镜像过大 "+d.Name);
                    node.Element("file_name").Value=name;
                    report.AppendLine($"{i},{d.Name},0x{src.Start:X},0x{d.Start:X},0x{d.Size:X},{source},{size},{files[name]}");
                }
            }
            const string da="DA_Q10_FULL_RECOVERY.bin";
            copy("Assets/"+da,da);copy("Assets/flash.xsd","flash.xsd");
            xml.Save(Path.Combine(tmp,"scatter-full.xml"));
            var entry=Template("entry.xml");
            entry.Root.Element("dagent").Value=Path.Combine(output,da);
            entry.Root.Element("scatter").Value=Path.Combine(output,"scatter-full.xml");
            entry.Save(Path.Combine(tmp,Entry));
            File.WriteAllText(Path.Combine(tmp,"partitions.csv"),report.ToString(),Encoding.UTF8);
            File.WriteAllText(Path.Combine(tmp,"README.txt"),"COMPAL CAT Q10 · "+fw.Name+" · 仅适用于所选备份对应的设备\r\n项目 "+p.Label+(p.OwnHash==null?"":"\r\n已采用用户确认的原机 nvdata 单独回读，SHA-256 "+p.OwnHash)+"\r\n备份 SHA-256 "+p.Hash+
                "\r\n本包固定路径 "+output+@"\flash-full.xml"+
                (fw.DualLab?"\r\nA、B 槽均写入 PPE "+Firmware.LabName+"。根卷含 R4 快充和 PPE 诊断。已重排设备请用增量包。":fw.Lab6?"\r\n实验版，尚未上板。A 槽为 PPE Lab6，B 槽为普通 P20。根卷含 R4 快充和 PPE 诊断。已重排设备日常更新请用增量包。":"")+
                "\r\n不要移动目录。仅适用于所选备份对应的设备。格式化前先确认备份可读，按原 Q10 重排刷机步骤操作。完成手动格式化后使用 Download Only，44 项全选。PMT 由 DA 建立。"+
                "\r\n不迁移旧系统配置或 user_data 文件。保留原始备份。无线 "+(fw.ProfileNote.Length>0?"CAT-Q10-5G":"CAT-Q10-2.4G / CAT-Q10-5G")+"，密码 12345678。后台 root / password。USB 192.168.77.1。"+(fw.Id=="16"||fw.Lab6||fw.DualLab||fw.Development?"Wi-Fi 和 LAN 共用此地址。":"Wi-Fi 192.168.78.1 或 192.168.79.1。"),Encoding.UTF8);
            if(fw.ProfileNote.Length>0)File.AppendAllText(Path.Combine(tmp,"README.txt"),"\r\n"+fw.ProfileNote+"\r\n",Encoding.UTF8);
            foreach(string name in new[]{Entry,"scatter-full.xml","partitions.csv","README.txt"})files.Add(name,Sha(Path.Combine(tmp,name)));
            File.WriteAllLines(Path.Combine(tmp,"SHA256SUMS"),files.Select(x=>x.Value+"  "+x.Key.Replace('\\','/')),Encoding.ASCII);
            VerifyFull(tmp,output,p,fw,false);
            if(reserve){
                ApplyReserve(tmp,nodes,files,false);
                ValidateOutput(tmp,output,p,fw);
            }
            Directory.Move(tmp,output);
            return output;
        }catch{if(Directory.Exists(tmp))Directory.Delete(tmp,true);throw;}
    }
    public static void ValidateOutput(string dir,string final,Project p,Firmware fw){
        VerifyFull(dir,final,p,fw,final.TrimEnd('\\').EndsWith("_BB128",StringComparison.OrdinalIgnoreCase));
    }
    static void VerifyFull(string dir,string final,Project p,Firmware fw,bool experimental){
        ValidateHome(final);
        var files=File.ReadAllLines(Path.Combine(dir,"SHA256SUMS")).ToDictionary(line=>line.Substring(66).Replace('/','\\'),line=>line.Substring(0,64));
        Check(files.Count==(fw.Lab6?49:48)+(experimental?1:0)&&files.ContainsKey(ReserveReport)==experimental,"文件清单不完整。");
        if(fw.Lab6)Check(files[@"images\boot-p20.img"]==fw.Hash("Assets/boot-p20.img"),"B 槽版本错误");
        int i=0;
        foreach(var kv in files){
            Check(Regex.IsMatch(kv.Key,@"^(images\\)?[a-zA-Z0-9_.-]+$")&&Sha(Path.Combine(dir,kv.Key))==kv.Value,"刷机包校验失败 "+kv.Key);
            Status(70+20*++i/files.Count,"核对输出文件   "+i+" / "+files.Count);
        }
        var entry=XElement.Load(Path.Combine(dir,Entry));
        Check((string)entry.Element("dagent")==Path.Combine(final,"DA_Q10_FULL_RECOVERY.bin")&&
              (string)entry.Element("scatter")==Path.Combine(final,"scatter-full.xml"),"XML 路径已失效，需重新出包。");
        var nodes=XElement.Load(Path.Combine(dir,"scatter-full.xml")).Element("storage_type").Elements("partition_index").ToArray();
        ValidateMap(nodes);
        using(var f=File.OpenRead(p.Rom)){
            var source=(p.NewLayout?Current:Old).ToDictionary(x=>x.Name);
            int step=0;
            foreach(var x in nodes.Take(44)){
                Status(90+9*++step/44,"比对原机分区");
                var name=(string)x.Element("file_name");
                string key=(string)x.Element("partition_name");
                var part=source[key];
                bool loader=key=="preloader"||key=="preloader_backup";
                bool boot=key=="boot_a"||key=="boot_b";
                string expected=loader?"preloader.bin":fw.Lab6&&key=="boot_b"?"boot-p20.img":boot?"boot.img":key=="rootfs_a"?"rootfs.ubi":key+".img";
                Check(name==@"images\"+expected&&files.ContainsKey(name)&&new FileInfo(Path.Combine(dir,name)).Length<=Number(x,"partition_size"),"分区文件错误 "+name);
                if(experimental&&!boot&&!loader&&key!="rootfs_a"){
                    byte[] original;
                    if(key=="nvdata"&&p.OwnNv!=null){
                        original=File.ReadAllBytes(p.OwnNv);
                        Check(Digest(original)==p.OwnHash,"补充回读文件已改变");
                    }else{
                        f.Position=part.Start;
                        using(var reader=new BinaryReader(f,Encoding.UTF8,true))original=reader.ReadBytes((int)part.Size);
                        Check(original.Length==part.Size,"备份截断 "+key);
                    }
                    Check(Digest(Plan(key,original).Image)==files[name],"退避后的有效内容与原分区不符 "+key);
                }
                else if(key=="nvdata"&&p.OwnNv!=null)Check(OwnData(p)==files[name],"原机补充回读不一致");
                else if(loader)
                    Check(files[name]==p.LoaderHash && StreamPart(f,part.Start+0x40000,p.LoaderBytes)==files[name],"引导与本机回读不符");
                else if(!boot&&key!="rootfs_a")
                    Check(StreamPart(f,part.Start,part.Size)==files[name],"镜像与备份原分区不一致 "+key);
            }
        }
        foreach(var asset in new[]{"boot.img","rootfs.ubi","DA_Q10_FULL_RECOVERY.bin"}){
            var rel=asset.StartsWith("DA_")?asset:@"images\"+asset;
            var hash=files[rel];
            if(experimental&&asset=="boot.img"&&hash!=fw.Hash("Assets/boot.img")){
                var bootBytes=File.ReadAllBytes(Path.Combine(dir,rel));
                Check(bootBytes.Length==BootLength(bootBytes),"引导签名长度异常");
                Array.Resize(ref bootBytes,0x2000000);
                hash=Digest(bootBytes);
            }
            Check(hash==fw.Hash("Assets/"+asset),"固件版本不匹配 "+asset);
        }
        Check(File.ReadAllText(Path.Combine(dir,"README.txt")).Contains(p.Hash),"项目与刷机包不匹配。");
    }
}
