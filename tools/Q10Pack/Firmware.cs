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
#if P20_LAB91
    public const string Edition="Lab91";
#elif P20_LAB90
    public const string Edition="Lab90";
#elif P20_LAB89
    public const string Edition="Lab89";
#elif P20_LAB88
    public const string Edition="Lab88";
#elif P20_LAB87
    public const string Edition="Lab87";
#elif P20_LAB86
    public const string Edition="Lab86";
#elif P20_LAB85
    public const string Edition="Lab85";
#elif P20_LAB84
    public const string Edition="Lab84";
#elif P20_LAB83
    public const string Edition="Lab83";
#elif P20_LAB82
    public const string Edition="Lab82";
#elif P20_LAB81
    public const string Edition="Lab81";
#elif P20_LAB80
    public const string Edition="Lab80";
#elif P20_LAB79
    public const string Edition="Lab79";
#elif P20_LAB78
    public const string Edition="Lab78";
#elif P20_LAB77
    public const string Edition="Lab77";
#elif P20_LAB76
    public const string Edition="Lab76";
#elif P20_LAB75
    public const string Edition="Lab75";
#elif P20_LAB74
    public const string Edition="Lab74";
#elif P20_LAB73
    public const string Edition="Lab73";
#elif P20_LAB72
    public const string Edition="Lab72";
#elif P20_LAB71
    public const string Edition="Lab71";
#elif P20_LAB70
    public const string Edition="Lab70";
#elif P20_LAB69
    public const string Edition="Lab69";
#elif P20_LAB68
    public const string Edition="Lab68";
#elif P20_LAB67
    public const string Edition="Lab67";
#elif P20_LAB66
    public const string Edition="Lab66";
#elif P20_LAB65
    public const string Edition="Lab65";
#elif P20_LAB64
    public const string Edition="Lab64";
#elif P20_LAB63
    public const string Edition="Lab63";
#elif P20_LAB62
    public const string Edition="Lab62";
#elif P20_LAB61
    public const string Edition="Lab61";
#elif P20_LAB60
    public const string Edition="Lab60";
#elif P20_LAB59
    public const string Edition="Lab59";
#elif P20_LAB58
    public const string Edition="Lab58";
#elif P20_LAB57
    public const string Edition="Lab57";
#elif P20_LAB56
    public const string Edition="Lab56";
#elif P20_LAB55
    public const string Edition="Lab55";
#elif P20_LAB54
    public const string Edition="Lab54";
#elif P20_LAB53
    public const string Edition="Lab53";
#elif P20_LAB52
    public const string Edition="Lab52";
#elif P20_LAB51
    public const string Edition="Lab51";
#elif P20_LAB50
    public const string Edition="Lab50";
#elif P20_LAB49
    public const string Edition="Lab49";
#elif P20_LAB48
    public const string Edition="Lab48";
#elif P20_LAB47
    public const string Edition="Lab47";
#elif P20_LAB46
    public const string Edition="Lab46";
#elif P20_LAB45
    public const string Edition="Lab45";
#elif P20_LAB44
    public const string Edition="Lab44";
#elif P20_LAB43
    public const string Edition="Lab43";
#elif P20_LAB42P
    public const string Edition="Lab42P";
#elif P20_LAB42
    public const string Edition="Lab42";
#elif P20_LAB41
    public const string Edition="Lab41";
#elif P20_LAB40
    public const string Edition="Lab40";
#elif P20_LAB39
    public const string Edition="Lab39";
#elif P20_LAB38
    public const string Edition="Lab38";
#elif P20_LAB37
    public const string Edition="Lab37";
#elif P20_LAB36
    public const string Edition="Lab36";
#elif P20_LAB35
    public const string Edition="Lab35";
#elif P20_LAB34
    public const string Edition="Lab34";
#elif P20_LAB33
    public const string Edition="Lab33";
#elif P20_LAB32
    public const string Edition="Lab32";
#elif P20_LAB31
    public const string Edition="Lab31";
#elif P20_LAB30
    public const string Edition="Lab30";
#elif P20_LAB29
    public const string Edition="Lab29";
#elif P20_LAB28
    public const string Edition="Lab28";
#elif P20_LAB27
    public const string Edition="Lab27";
#elif P20_LAB26
    public const string Edition="Lab26";
#elif P20_LAB25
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
    public static bool HasDirectPower=>Edition=="Lab32" || Edition=="Lab33" || Edition=="Lab34" || Edition=="Lab35" || Edition=="Lab36" || Edition=="Lab37" || Edition=="Lab38" || Edition=="Lab39" || Edition=="Lab40" || Edition=="Lab41" || Edition=="Lab42" || Edition=="Lab42P" || Edition=="Lab43" || Edition=="Lab44" || Edition=="Lab45" || Edition=="Lab46" || Edition=="Lab47" || Edition=="Lab48" || Edition=="Lab49" || Edition=="Lab50" || Edition=="Lab51" || Edition=="Lab52" || Edition=="Lab53" || Edition=="Lab54" || Edition=="Lab55" || Edition=="Lab56" || Edition=="Lab57" || Edition=="Lab58" || Edition=="Lab59" || Edition=="Lab60" || Edition=="Lab61" || Edition=="Lab62" || Edition=="Lab63" || Edition=="Lab64" || Edition=="Lab65" || Edition=="Lab66" || Edition=="Lab67" || Edition=="Lab68" || Edition=="Lab69" || Edition=="Lab70" || Edition=="Lab71" || Edition=="Lab72" || Edition=="Lab73" || Edition=="Lab74" || Edition=="Lab75" || Edition=="Lab76" || Edition=="Lab77" || Edition=="Lab78" || Edition=="Lab79" || Edition=="Lab80" || Edition=="Lab81" || Edition=="Lab82" || Edition=="Lab83" || Edition=="Lab84" || Edition=="Lab85" || Edition=="Lab86" || Edition=="Lab87" || Edition=="Lab88" || Edition=="Lab89" || (Edition=="Lab90" || Edition=="Lab91");
    public bool Lab37Power=>Internal && Boot=="boot-p16-lab37.img";
    public bool DirectUsb=>Internal && (Root=="rootfs-usb.ubi" || ((Edition=="Lab89" || (Edition=="Lab90" || Edition=="Lab91")) && (Boot=="boot-p16.img" || Lab37Power)));
    public bool P16Power=>Internal && (Boot=="boot-p16.img" || DirectUsb);
#if P20_LAB89E
    public const bool Early9V=true;
#else
    public const bool Early9V=false;
#endif
    public static string Release=>Early9V?"Lab89E":Edition;
    public string Variant=>Release+(Lab37Power?"_DirectPower37":DirectUsb?"_DirectPowerUSB":P16Power?(HasDirectPower?"_DirectPower":"_P16Power"):"");
    public bool Development=>Internal && Edition.Length>0;
    public bool Lab90Direct=>(Edition=="Lab90" || Edition=="Lab91") && DirectUsb;
    public const string BatteryWarning="无电池用户禁止刷普通版";
    public bool BatteryOnly=>Internal && Edition=="Lab91" && !P16Power;
    string SupplyLabel=>Edition=="Lab91"?(BatteryOnly?"普通版（仅限有电池）":Lab37Power?"9V直供电（无电池、电容版）":"5V直供电（无电池、电容版）"):Lab37Power?"直供电-主动申请-9V":"直供电-无干预-5V";
    public string Name=>BatteryOnly || Lab90Direct?"P20-"+Release+" "+SupplyLabel:Development?"P20-"+(HasDirectPower?Release+(Lab37Power?" 直供电版 · Lab37 兼容实验":P16Power?" 直供电版":" 普通版"):Variant):DualLab?"P20 "+LabName+" A+B":Lab6?"P20 PPE Lab6":"PRODUCT"+Id;
    public bool Internal=>Folder==null;
    public const string DirectWarning="直供电版严禁接电池";
    public string ProfileNote=>BatteryOnly?BatteryWarning+"。":
        Edition=="Lab91" && DirectUsb?DirectWarning+"。扩展坞和网卡需外接 5V 电源。\r\n使用受电扩展坞模式时，禁止连接电脑或手机主机。":
        DirectUsb?
        (Lab90Direct?(Lab37Power?"Lab37 仅供无电池单板。保留 CHG_EN 上电原值，内核早期在专用充电口尝试申请 9 V。":"P16 仅供无电池单板。保留电压保护，不主动请求 9 V。CPU 上限 1 GHz，最高调频档 937 MHz。")+
        "严禁接电池。":Early9V?(Lab37Power?"Lab37 保留电芯恒压和补偿原值。":"P16 保留电芯保护。")+
        "严禁接电池。内核在读取 USB 设置前识别专用充电口，尝试 9 V 仅供电，无需 NTC。":
        Lab37Power?"Lab37 无干预直供实验。严禁接电池。不设置电芯恒压和补偿，不主动请求快充。":(Edition=="Lab89"?"L89":"Lab73")+" 直供电版保留 P16 电芯保护，仅供无电池单板使用。")+
        "USB 默认自动切换。网卡需外部 5 V 供电。受电扩展坞实验模式仅切换数据角色，禁止连接电脑或手机主机。不启用反向供电，不支持 PD 角色交换。未实测冷启动和网卡。请配套更新 boot_a、boot_b、rootfs_a。":
        !Development||!HasDirectPower?"":(P16Power?
        "直供电版仅供无电池单板等特殊需求使用。有电池请选普通版。采用 P16 供电策略，仅支持 USB 从机，不支持 OTG 反向供电或无电池主动请求 9 V。":
        "普通版适用于有电池的 Q10，支持 USB 自动主从切换。"+((Edition=="Lab90" || Edition=="Lab91")?"0% 后持续记录电压，可在供电管理导出。温度未知时不主动请求快充。":Early9V?"温度未知时不主动请求快充，不额外锁定停充。请使用匹配的电池温度探头。":Edition=="Lab89"?"缺少温度探头时，仅供电协商会在本次启动保持停充。":""))+"默认开启 5 GHz，关闭 2.4 GHz。";
    public override string ToString()=>BatteryOnly || Lab90Direct?SupplyLabel:Early9V&&DirectUsb?(Lab37Power?"直供 · Lab37 早期 9V":"直供 · P16 早期 9V"):Lab37Power?"直供 · Lab37 无干预":DirectUsb?(Edition=="Lab89"?"直供 · P16 电源":"直供 · Lab73 电源"):Development&&HasDirectPower?(P16Power?"直供电版 · 特殊需求":"普通版 · 有电池推荐"):Name+(Internal?"   ·   内置":"   ·   本地");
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
#if P20_LAB91 || P20_LAB90 || P20_LAB89 || P20_LAB88 || P20_LAB87 || P20_LAB86 || P20_LAB85 || P20_LAB84 || P20_LAB83 || P20_LAB82 || P20_LAB81 || P20_LAB80 || P20_LAB79 || P20_LAB78 || P20_LAB77 || P20_LAB76 || P20_LAB75 || P20_LAB74 || P20_LAB73 || P20_LAB72 || P20_LAB71 || P20_LAB70 || P20_LAB69 || P20_LAB68 || P20_LAB67 || P20_LAB66 || P20_LAB65 || P20_LAB64 || P20_LAB63 || P20_LAB62 || P20_LAB61 || P20_LAB60 || P20_LAB59 || P20_LAB58 || P20_LAB57 || P20_LAB56 || P20_LAB55 || P20_LAB54 || P20_LAB53 || P20_LAB52 || P20_LAB51 || P20_LAB50 || P20_LAB49 || P20_LAB48 || P20_LAB47 || P20_LAB46 || P20_LAB45 || P20_LAB44 || P20_LAB43 || P20_LAB42P || P20_LAB42 || P20_LAB41 || P20_LAB40 || P20_LAB39 || P20_LAB38 || P20_LAB37 || P20_LAB36 || P20_LAB35 || P20_LAB34 || P20_LAB33 || P20_LAB32 || P20_LAB31
#if P20_LAB91
        yield return new Firmware("20",null,"boot-p16-lab37.img",null,Data.Files["Assets/boot-p16-lab37.img"],Latest.RootHash);
        yield return new Firmware("20",null,"boot-p16.img",null,Data.Files["Assets/boot-p16.img"],Latest.RootHash);
#elif P20_LAB90 || P20_LAB89
        yield return new Firmware("20",null,"boot-p16.img",null,Data.Files["Assets/boot-p16.img"],Latest.RootHash);
        yield return new Firmware("20",null,"boot-p16-lab37.img",null,Data.Files["Assets/boot-p16-lab37.img"],Latest.RootHash);
#elif P16_LAB37_COMPAT
        yield return new Firmware("20",null,"boot-p16-usb.img","rootfs-usb.ubi",
            Data.Files["Assets/boot-p16-usb.img"],Data.Files["Assets/rootfs-usb.ubi"]);
        yield return new Firmware("20",null,"boot-p16-lab37.img","rootfs-usb.ubi",
            Data.Files["Assets/boot-p16-lab37.img"],Data.Files["Assets/rootfs-usb.ubi"]);
#else
        yield return new Firmware("20",null,"boot-p16.img",null,Data.Files["Assets/boot-p16.img"],Latest.RootHash);
#endif
#endif
#if !P20_LAB91
        foreach(var f in Local){
            foreach(var parent in new[]{@"C:\",Package.Downloads,AppDomain.CurrentDomain.BaseDirectory,Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Versions")}){
                string dir=Path.Combine(parent,f.Folder);
                if(!File.Exists(Path.Combine(dir,f.Boot))||!File.Exists(Path.Combine(dir,f.Root))) continue;
                yield return new Firmware(f.Id,dir,f.Boot,f.Root,f.BootHash,f.RootHash);
                break;
            }
        }
#endif
    }
    public string Hash(string src)=>src=="Assets/boot.img"?BootHash:src=="Assets/rootfs.ubi"?RootHash:Data.Files[src];
    public string EmbeddedAsset(string src){
        if(Internal && src=="Assets/boot.img" && Boot!=null)return "Assets/"+Boot;
        if(Internal && src=="Assets/rootfs.ubi" && Root!=null)return "Assets/"+Root;
        return src;
    }
    public string ExternalPath(string src){
        if(Internal)return null;
        if(src=="Assets/boot.img")return Path.Combine(Folder,Boot);
        if(src=="Assets/rootfs.ubi")return Path.Combine(Folder,Root);
        return null;
    }
}
