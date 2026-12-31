using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Security.Cryptography;
using System.Xml.Linq;

static partial class Package {
    const int Block=0x40000, Target=128;
    const string ReserveReport="bad-blocks.csv";

    static string Digest(byte[] data){
        using(var h=SHA256.Create())return Hex(h.ComputeHash(data));
    }
    static bool All(byte[] data,int pos,int count,byte value){
        for(int end=pos+count;pos<end;pos++)if(data[pos]!=value)return false;
        return true;
    }
    static int Align(int size,int unit)=>checked((size+unit-1)/unit*unit);
    // Only called on hash-verified Lab54/Lab55/Lab56/Lab57/Lab58/Lab59/Lab60/Lab61/Lab62/Lab63/Lab64/Lab65/Lab66/Lab67/Lab68/Lab69/Lab70/Lab71/Lab72/Lab73/Lab74/Lab75/Lab76/Lab77/Lab78/Lab79/Lab80/Lab81/Lab82/Lab83/Lab84/Lab85/Lab86/Lab87/Lab88/Lab89/Lab90/Lab91 Android v2 images. Preserve both MTK
    // certificates in full, including any zero bytes at the end of a signature.
    static int BootLength(byte[] b){
        Check(b.Length>=2048&&Encoding.ASCII.GetString(b,0,8)=="ANDROID!"&&
              BitConverter.ToInt32(b,36)==2048&&BitConverter.ToInt32(b,40)==2&&
              BitConverter.ToInt32(b,16)==0&&BitConverter.ToInt32(b,24)==0,"不支持的 boot 格式");
        int end=checked(2048+Align(BitConverter.ToInt32(b,8),2048)+Align(BitConverter.ToInt32(b,1648),2048));
        foreach(string cert in new[]{"cert1","cert2"}){
            end=Align(end,16);
            Check(end>=2048&&end<=b.Length-512&&BitConverter.ToUInt32(b,end)==0x58881688&&
                  BitConverter.ToInt32(b,end+52)==512&&Encoding.ASCII.GetString(b,end+8,6)==cert+"\0","boot 证书边界异常");
            int len=BitConverter.ToInt32(b,end+4);
            Check(len>0&&len<=b.Length-end-512,"boot 证书长度异常");
            end+=512+len;
        }
        end=Align(end,Block);
        Check(end<=b.Length&&All(b,end,b.Length-end,0),"boot 签名后存在非零数据，拒绝裁剪。");
        return end;
    }

    sealed class ReservePlan {
        public byte[] Image;
        public string Method;
        public int UbiMinimum;
        public long Original;
        public string Sha;
        public ReservePlan(byte[] image,string method,int min=0){
            Image=image;Method=method;UbiMinimum=min;
        }
    }
    static ReservePlan Plan(string name,byte[] b){
        if(name=="protect"||name=="nvdata"||name=="persist_data"||name=="oeminfo"||name=="rootfs_a")
            return UbiPlan(name,b);
        if(name=="preloader"||name=="preloader_backup")return new ReservePlan(b,"SV5 保持原样");
        if(name=="boot_a"||name=="boot_b"){
            if((Firmware.Edition!="Lab54" && Firmware.Edition!="Lab55" && Firmware.Edition!="Lab56" && Firmware.Edition!="Lab57" && Firmware.Edition!="Lab58" && Firmware.Edition!="Lab59" && Firmware.Edition!="Lab60" && Firmware.Edition!="Lab61" && Firmware.Edition!="Lab62" && Firmware.Edition!="Lab63" && Firmware.Edition!="Lab64" && Firmware.Edition!="Lab65" && Firmware.Edition!="Lab66" && Firmware.Edition!="Lab67" && Firmware.Edition!="Lab68" && Firmware.Edition!="Lab69" && Firmware.Edition!="Lab70" && Firmware.Edition!="Lab71" && Firmware.Edition!="Lab72" && Firmware.Edition!="Lab73" && Firmware.Edition!="Lab74" && Firmware.Edition!="Lab75" && Firmware.Edition!="Lab76" && Firmware.Edition!="Lab77" && Firmware.Edition!="Lab78" && Firmware.Edition!="Lab79" && Firmware.Edition!="Lab80" && Firmware.Edition!="Lab81" && Firmware.Edition!="Lab82" && Firmware.Edition!="Lab83" && Firmware.Edition!="Lab84" && Firmware.Edition!="Lab85" && Firmware.Edition!="Lab86" && Firmware.Edition!="Lab87" && Firmware.Edition!="Lab88" && Firmware.Edition!="Lab89" && Firmware.Edition!="Lab90" && Firmware.Edition!="Lab91")||b.Length!=0x2000000)return new ReservePlan(b,"原始引导");
            Array.Resize(ref b,BootLength(b));
            return new ReservePlan(b,"保留签名及块对齐");
        }
        Check(b.Length>0&&b.Length%Block==0,name+" 不是整块镜像");
        int n=b.Length;
        while(n>Block&&All(b,n-Block,Block,255))n-=Block;
        if(n==b.Length)return new ReservePlan(b,"保持原样");
        Array.Resize(ref b,n);
        return new ReservePlan(b,"裁剪末尾整块 FF");
    }

    static ReservePlan UbiPlan(string name,byte[] b){
        Check(b.Length>0&&b.Length%Block==0,name+" UBI 长度异常");
        const uint layout=0x7fffefff;
        var kept=new List<int>();
        var tables=new Dictionary<uint,int>();
        uint seq=0;
        for(int i=0;i<b.Length;i+=Block){
            if(All(b,i,Block,255))continue;
            string err=name+" UBI 第 "+(i/Block)+" 块";
            Check(BE(b,i)==0x55424923&&b[i+4]==1&&Crc(b,i,60)&&BE(b,i+16)==4096&&BE(b,i+20)==8192,err+" EC 或几何校验失败");
            uint next=BE(b,i+24);
            if(seq==0)seq=next;
            Check(next==0||seq==next,err+" 镜像序号冲突");
            int v=i+4096;
            if(All(b,v,Block-4096,255)){
                Check(All(b,i+64,4032,0)||All(b,i+64,4032,255),err+" EC 页有额外内容");
                continue;
            }
            Check(BE(b,v)==0x55424921&&b[v+4]==1&&Crc(b,v,60),err+" VID 校验失败");
            uint id=BE(b,v+8),lnum=BE(b,v+12);
            if(id==layout){
                Check(lnum<2&&!tables.ContainsKey(lnum),err+" 卷表副本异常");
                tables.Add(lnum,i+8192);
            }else Check(id<128,err+" 不支持重排的 UBI 内部卷");
            kept.Add(i);
        }
        Check(tables.Count==2,name+" 缺少 UBI 卷表");
        int a=tables[0],z=tables[1],reserved=0;
        for(int k=0;k<128;k++){
            int rec=a+k*172;
            Check(Crc(b,rec,168)&&Crc(b,z+k*172,168),name+" 卷表 CRC 错误");
            for(int j=0;j<172;j++)Check(b[rec+j]==b[z+k*172+j],name+" 两份卷表不一致");
            Check(b[rec+13]==0,name+" 卷更新未完成");
            reserved=checked(reserved+(int)BE(b,rec));
        }
        Check(reserved>0,name+" 空卷表");
        foreach(int i in kept){
            uint id=BE(b,i+4104);
            Check(id==layout||BE(b,i+4108)<BE(b,a+(int)id*172),name+" 逻辑块超出卷表");
        }
        // Two layout PEBs plus wear-leveling and atomic change. This is a
        // capacity floor, not a guarantee that the filesystem will mount.
        int min=checked(reserved+4);
        if(name=="rootfs_a"||kept.Count*Block==b.Length)return new ReservePlan(b,"UBI 原样校验",min);
        var output=new byte[kept.Count*Block];
        for(int j=0;j<kept.Count;j++)Buffer.BlockCopy(b,kept[j],output,j*Block,Block);
        return new ReservePlan(output,"UBI 仅移除空闲块",min);
    }

    // Only work on verified staging files. BuildCore removes the entire
    // staging directory if any partition or hash fails.
    static void ApplyReserve(string dir,XElement[] nodes,SortedDictionary<string,string> files,bool update){
        var plans=new Dictionary<string,ReservePlan>();
        var csv=new StringBuilder("分区,起点,分区块数,原始字节,输出字节,写入块数,写入余量块,UBI最低块数,预算内可退避块,处理方式,结论,输出SHA256\r\n");
        string parts=Path.Combine(dir,"partitions.csv");
        var rows=update?null:File.ReadAllLines(parts);
        var zero=new List<string>();
        int count=0;
        for(int i=0;i<44;i++){
            var node=nodes[i];
            if((string)node.Element("is_download")!="true")continue;
            var part=Current[i];
            string name=part.Name,rel=(string)node.Element("file_name");
            Status(90+i*9/44,"坏块处理-实验性   "+name);
            if(!plans.TryGetValue(rel,out var plan)){
                var path=Path.Combine(dir,rel);
                var src=File.ReadAllBytes(path);
                Check(Digest(src)==files[rel],name+" 源文件已改变");
                plan=Plan(name,src);
                plan.Original=src.Length;
                plan.Sha=Digest(plan.Image);
                if(plan.Image.Length!=src.Length)File.WriteAllBytes(path,plan.Image);
                files[rel]=plan.Sha;
                plans.Add(rel,plan);
                plan.Image=null;
            }
            long bytes=new FileInfo(Path.Combine(dir,rel)).Length;
            int total=(int)(part.Size/Block),needed=(int)((bytes+Block-1)/Block);
            int spare=total-needed,limit=Math.Min(Target,total-Math.Max(needed,plan.UbiMinimum));
            Check(bytes>0&&limit>=0,name+" 镜像或 UBI 卷容量超过分区");
            // The DA builds its own boot headers and copies. Byte length
            // alone cannot certify an affected bootloader region.
            if(i<2)limit=0;
            string result=i<2?"引导区需单独核实":limit==0?"无余量":limit<Target?"局部受限":"达到目标";
            if(limit==0&&i>=2)zero.Add(name);
            if(limit==Target)count++;
            csv.AppendLine($"{name},0x{part.Start:X},{total},{plan.Original},{bytes},{needed},{spare},{plan.UbiMinimum},{limit},{plan.Method},{result},{plan.Sha}");
            if(!update){
                var columns=rows[i+1].Split(',');
                Check(columns.Length==8&&columns[1]==name,"分区清单顺序异常");
                columns[6]=bytes.ToString();columns[7]=plan.Sha;
                rows[i+1]=String.Join(",",columns);
            }
        }
        string note="\r\n坏块处理-实验性  ·  BB128\r\n"+
            "整片按 128 块（32 MiB）做容量预算。每块 256 KiB。分区独立计算，余量不跨区借用。\r\n"+
            "无需日志，生成器不读取板上坏块表。实际坏块分布未知。"+
            $"\r\n{count} 个所选分区达到 128 块余量。"+(zero.Count==0?"":"无退避空间的普通分区有 "+String.Join("、",zero)+"。")+"\r\n"+
            "详见 bad-blocks.csv。UBI 最低块数含卷表声明容量及 4 个管理块。引导区按零容忍核对。\r\n"+
            "实际跳坏块由原 DA 执行。未修改分区表、BBT 或内核运行时预留参数。不能保证任意 128 个坏块均可启动。\r\n"+
            "分区表已匹配时不要重复格式化。不能恢复其他设备缺失的原机标识和校准数据。\r\n";
        var readme=Path.Combine(dir,"README.txt");
        string text=File.ReadAllText(readme).Replace("格式化前先确认备份可读，按原 Q10 重排刷机步骤操作。完成手动格式化后使用 Download Only，44 项全选。PMT 由 DA 建立。","使用已匹配的 44 分区表时选 Download Only，44 项全选，不要再次格式化。");
        File.WriteAllText(readme,text+note,Encoding.UTF8);
        File.WriteAllText(Path.Combine(dir,ReserveReport),csv.ToString(),Encoding.UTF8);
        if(!update){
            File.WriteAllLines(parts,rows,Encoding.UTF8);
            files["partitions.csv"]=Sha(parts);
        }
        files["README.txt"]=Sha(Path.Combine(dir,"README.txt"));
        files.Add(ReserveReport,Sha(Path.Combine(dir,ReserveReport)));
        foreach(var pair in files)Check(Sha(Path.Combine(dir,pair.Key))==pair.Value,"实验包回读校验失败 "+pair.Key);
        File.WriteAllLines(Path.Combine(dir,"SHA256SUMS"),files.Select(x=>x.Value+"  "+x.Key.Replace('\\','/')),Encoding.ASCII);
    }
}
