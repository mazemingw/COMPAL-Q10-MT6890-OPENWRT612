using System;
using System.Collections.Generic;
using System.IO;
sealed class Firmware {
    public readonly string Id,Folder,Boot,Root,BootHash,RootHash;
    public bool Lab6=>Internal && Data.Files.ContainsKey("Assets/boot-p20.img");
#if PPE_LAB7_AB
    public const string LabName="Lab7";
#else
    public const string LabName="Lab6";
#endif
#if PPE_LAB6_AB || PPE_LAB7_AB
    public bool DualLab=>Internal;
#else
    public bool DualLab=>false;
#endif
#if P20_LAB25
    public const string Edition="Lab25";
#elif P20_LAB24
    public const string Edition="Lab24";
#elif P20_LAB23
    public const string Edition="Lab23";
#elif P20_LAB22
    public const string Edition="Lab22";
#elif P20_LAB21
    public const string Edition="Lab21";
#elif P20_LAB20
    public const string Edition="Lab20";
#elif P20_LAB19
    public const string Edition="Lab19";
#elif P20_LAB18
    public const string Edition="Lab18";
#elif P20_LAB17
    public const string Edition="Lab17";
#elif P20_LAB16
    public const string Edition="Lab16";
#elif P20_LAB15
    public const string Edition="Lab15";
#elif P20_LAB14
    public const string Edition="Lab14";
#elif P20_LAB13
    public const string Edition="Lab13";
#elif P20_LAB12
    public const string Edition="Lab12";
#elif P20_LAB11
    public const string Edition="Lab11";
#elif P20_LAB10
    public const string Edition="Lab10";
#elif P20_LAB9
    public const string Edition="Lab9";
#elif P20_LAB8
    public const string Edition="Lab8";
#else
    public const string Edition="";
#endif
    public bool Development=>Internal && Edition.Length>0;
    public string Name=>Development?"P20-"+Edition:DualLab?"P20 "+LabName+" A+B":Lab6?"P20 PPE Lab6":"PRODUCT"+Id;
    public bool Internal=>Folder==null;
    public override string ToString()=>Name+(Internal?"   ·   内置":"   ·   本地");
    Firmware(string id,string folder,string boot,string root,string bh,string rh) {
        Id=id;Folder=folder;Boot=boot;Root=root;BootHash=bh;RootHash=rh;
    }
    public static readonly Firmware Latest=new Firmware("20",null,null,null,Data.Files["Assets/boot.img"],Data.Files["Assets/rootfs.ubi"]);
    static readonly Firmware[] Local={
        // Only allow audited builds that load factory data on the target.
        new Firmware("19","Q10-P19","images/boot.img","images/rootfs-p19.ubi","be9cb05474f3037dc4f7747e8e4cf781f4e4182e781168d984c8bc54219f53da","ebfd47c10c7a1ad6e5e91f3b554f96a96ea3415362f25f7d26d420d7d69853b2"),
        new Firmware("18","Q10-P18","images/boot.img","images/rootfs-p18.ubi","31ed2034216dd8e3fd78cbfa4cd69c89b5dda993503bb4dce75311f92ce1289e","812da1c847dded747c99ad755af82b77b5dcd58e251948cd3ee7bce2cbd36c42"),
        new Firmware("17","Q10-P17","images/boot.img","images/rootfs-p17.ubi","31ed2034216dd8e3fd78cbfa4cd69c89b5dda993503bb4dce75311f92ce1289e","55be2ab718c5aeb82bfc0dab89a897d4e8577832f9d88b4d458ad32fa0d8e49c"),
        new Firmware("16","Q10-P16","images/boot.img","images/rootfs-p16.ubi","31ed2034216dd8e3fd78cbfa4cd69c89b5dda993503bb4dce75311f92ce1289e","7aa3e77075513e99c3286417402600d6a325f6ba0c60a50e5d20158ec6182399"),
        new Firmware("15","Q10-P15","images/boot.img","images/rootfs-p15.ubi","fb6854ea5d7f88fda8926d9a6954214f9780d8dba0b7303fc446da9271c806ab","708141d07574a7f32029396d6399f2aa36c29860eb45477b44b8f3f5de9b60ef"),
        new Firmware("14","Q10-P14","images/boot.img","images/rootfs-p14.ubi","5ba92d8e09a20cb34fb901b3332621b071bf2eeb3b873b1ff153a6cda8cf9aa6","bb3aeff4aa7d080246294ba86af5f7774b69bdc551bb0f5251cad85c4a0d69cb"),
        new Firmware("13","Q10-P13","images/boot.img","images/rootfs-p13.ubi","5ba92d8e09a20cb34fb901b3332621b071bf2eeb3b873b1ff153a6cda8cf9aa6","586f3483026dcdef502db1920b3b4ca6af82e6da0260920fa9b2768d55568b20")
    };
    public static IEnumerable<Firmware> Choices(){
        yield return Latest;
        foreach(var f in Local){
            foreach(var parent in new[]{@"C:\",Package.Downloads,AppDomain.CurrentDomain.BaseDirectory,Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Versions")}){
                string dir=Path.Combine(parent,f.Folder);
                if(!File.Exists(Path.Combine(dir,f.Boot))||!File.Exists(Path.Combine(dir,f.Root))) continue;
                yield return new Firmware(f.Id,dir,f.Boot,f.Root,f.BootHash,f.RootHash);
                break;
            }
        }
    }
    public string Hash(string src)=>src=="Assets/boot.img"?BootHash:src=="Assets/rootfs.ubi"?RootHash:Data.Files[src];
    public string ExternalPath(string src){
        if(Internal)return null;
        if(src=="Assets/boot.img")return Path.Combine(Folder,Boot);
        if(src=="Assets/rootfs.ubi")return Path.Combine(Folder,Root);
        return null;
    }
}
