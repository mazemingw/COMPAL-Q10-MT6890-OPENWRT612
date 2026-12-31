package main

import("bytes";"crypto/ed25519";"crypto/sha256";"encoding/binary";"encoding/hex";"fmt";"hash/crc32";"io";"os";"strings";"strconv";"syscall";"unsafe")
var pub string
const version=20
const img="/tmp/q10-update/image.ubi"
const block=262144
const leb=253952
const abi="6.12.118-q10-openwrt-nvmex-P20-Lab91"
const label="COMPAL-Q10/v1/44/mt6890/"+abi
func must(e error){if e!=nil{panic(e)}}
func need(ok bool,s string){if !ok{panic(s)}}
func read(path string)string{b,e:=os.ReadFile(path);must(e);return strings.TrimSpace(string(b))}
func num(path string)int{n,e:=strconv.Atoi(read(path));must(e);return n}
func be(b []byte)uint32{return binary.BigEndian.Uint32(b)}
func valid(b []byte,magic string)bool{return string(b[:4])==magic&&b[4]==1&& ^crc32.ChecksumIEEE(b[:60])==be(b[60:])}
func msg(v int,n int64,hash []byte)[]byte{return []byte(fmt.Sprintf("%s/P%d/%d/%x",label,v,n,hash))}
func board(){
 need(read("/proc/sys/kernel/osrelease")==abi&&read("/sys/class/mtd/mtd43/name")=="rootfs_a"&&num("/sys/class/mtd/mtd43/size")==0x1de00000,"不兼容的内核或分区")
 need(num("/sys/class/ubi/ubi0/mtd_num")==43&&num("/sys/class/ubi/ubi0/ro_mode")==0&&read("/sys/class/ubi/ubi0_0/name")=="rootfs"&&num("/sys/class/ubi/ubi0_0/usable_eb_size")==leb,"根卷不匹配或不可写")
 need(num("/sys/class/ubi/ubi0_0/corrupted")==0&&num("/sys/class/ubi/ubi0_0/upd_marker")==0,"当前卷状态异常")
}
func check(f *os.File,device bool)(int,string,int){
 st,e:=f.Stat();must(e);n:=st.Size()-72
 need(st.Mode().IsRegular()&&n>2*block&&n%block==0&&n<=190<<20,"请选择完整的 Q10 LuCI 签名升级镜像")
 count:=int(n/block)-2
 if device{board();need(num("/sys/class/ubi/ubi0_0/reserved_ebs")>=count,"根卷容量不足")}
 b:=make([]byte,block);h:=sha256.New();var seq uint32
 for i:=0;i<count+2;i++{
 _,e=io.ReadFull(f,b);must(e);h.Write(b)
 if i==0{seq=be(b[24:])}
 need(valid(b,"UBI#")&&be(b[16:])==4096&&be(b[20:])==8192&&be(b[24:])==seq,"UBI 擦除块头损坏")
 v:=b[4096:];need(valid(v,"UBI!")&&v[5]==1,"UBI 卷头损坏")
 if i<2{need(be(v[8:])==0x7fffefff&&be(v[12:])==uint32(i)&&string(b[8208:8215])=="rootfs\x00","错误的卷表");continue}
 need(be(v[8:])==0&&be(v[12:])==uint32(i-2),"根卷顺序异常")
 if i==2{need(be(b[8192:])==0x31181006&&b[8212]==6&&binary.LittleEndian.Uint32(b[8228:])==leb,"UBIFS 几何不匹配")}
 }
 tail:=make([]byte,72);_,e=io.ReadFull(f,tail);must(e)
 ver:=int(be(tail[4:]));key,e:=hex.DecodeString(pub);must(e)
 need(string(tail[:4])=="Q10S"&&len(key)==32&&ed25519.Verify(key,msg(ver,n,h.Sum(nil)),tail[8:]),"签名校验失败")
 need(ver>=version,"禁止降级")
 return count,fmt.Sprintf("%x",h.Sum(nil)),ver
}
func writeVol(f *os.File,count int){
 mounts:=read("/proc/mounts")
 for _,line:=range strings.Split(mounts,"\n"){cols:=strings.Fields(line);if len(cols)<3{continue}
 need(cols[2]!="ubifs","旧根卷仍挂载")
 if cols[1]=="/"{need(cols[2]=="tmpfs"||cols[2]=="ramfs","未切入内存系统")}
 }
 need(read("/tmp/q10-update/approved")==expected,"未确认此镜像")
 out,e:=os.OpenFile("/dev/ubi0_0",os.O_RDWR|syscall.O_NOFOLLOW,0);must(e)
 st,e:=out.Stat();must(e);need(st.Mode()&os.ModeCharDevice!=0,"卷节点错误")
 size:=int64(count)*leb
 _,_,err:=syscall.Syscall(syscall.SYS_IOCTL,out.Fd(),0x40084f00,uintptr(unsafe.Pointer(&size)))
 if err!=0{panic(err)}
 started=true
 data:=make([]byte,leb);h:=sha256.New()
 for i:=0;i<count;i++{
 _,e=f.ReadAt(data,int64(i+2)*block+8192);must(e)
 h.Write(data);n,e:=out.Write(data);must(e);need(n==leb,"卷写入不完整")
 }
 must(out.Close());syscall.Sync()
 in,e:=os.Open("/dev/ubi0_0");must(e);defer in.Close()
 r:=sha256.New();_,e=io.CopyN(r,in,size);must(e)
 need(bytes.Equal(h.Sum(nil),r.Sum(nil)),"读回校验未通过")
 fmt.Println("Q10_VOLUME_READBACK_OK")
}
var expected string
var started bool
func main(){
 defer func(){if x:=recover();x!=nil{fmt.Fprintln(os.Stderr,x);if started{os.Exit(90)};os.Exit(1)}}()
 cmd:=os.Args[1];path:=img
 if cmd=="offline"{path=os.Args[2]}
 need(cmd=="offline"||cmd=="verify"||cmd=="write","invalid command")
 f,e:=os.OpenFile(path,os.O_RDONLY|syscall.O_NOFOLLOW,0);must(e);defer f.Close()
 count,digest,v:=check(f,cmd!="offline")
 expected=digest
 fmt.Printf("P%d %s\n",v,digest)
 if cmd=="write"{writeVol(f,count)}
}
