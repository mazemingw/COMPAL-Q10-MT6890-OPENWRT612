"""Apply the next overview delta to a staged Lab43 rootfs before cache generation."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
INCLUDE = Path("www/luci-static/resources/view/status/include")
RADIO = Path("usr/lib/q10/q10-radio.lua")


def replace(text, key, value):
    if text.count(key) != 1:
        raise ValueError("unexpected Lab43 source near " + key)
    return text.replace(key, value)


def radio(text):
    # reference/sdk-mipc/include/common/mipc_msg_tlv_const.h, cell_bandwidth.
    # Native EDMFAPP enums only. GTCAINFO uses different units.
    text = replace(text, 'function M.parse(raw)', """local bandwidth_mhz={
 NR={[0]=5,10,15,20,25,30,40,50,60,80,90,100,200,400},
 LTE={[0]=1.4,3,5,10,15,20}
}
function M.parse(raw)""")
    text = replace(text, 'arfcn=n,frequency_mhz=M.frequency(rat,n)} end',
                   'arfcn=n,frequency_mhz=M.frequency(rat,n),dl_bw_mhz=bandwidth_mhz[rat][tonumber(f[k+3])]} end')
    # Keep CPU sampling on the existing --cpu call. No sleep, files or extra RPC.
    return replace(
        text, " local result={model=model,display_hostname='CAT Q10',device_model='COMPAL CAT Q10'}",
        """ local result={model=model,display_hostname='CAT Q10',device_model='COMPAL CAT Q10'}
 local file=io.open('/proc/stat')
 if file then
  local line=file:read('*l') or ''
  file:close()
  local ticks={}
  for t in line:gmatch('%d+') do
   ticks[#ticks+1]=tonumber(t)
   if #ticks==8 then break end
  end
  if line:match('^cpu%s') and #ticks==8 then
   local total=0
   for _,t in ipairs(ticks) do total=total+t end
   result.total_ticks=total
   result.idle_ticks=ticks[4]+ticks[5]
  end
 end""")


def system_view(text):
    text = replace(text, "_('Target Platform'),(L.isObject(boardinfo.release)?boardinfo.release.target:''),",
                   "/* _('Target Platform'),(L.isObject(boardinfo.release)?boardinfo.release.target:''), */")
    start = text.index('var modes=')
    end = text.index('var table=', start)
    text = text[:start] + '/* CPU 调频仅在概览中隐藏。\n' + text[start:end] + '*/\n' + text[end:]
    text = replace(text, 'var callQ10CPU=', """let previousCPU;
function usage(cpu,uptime){
 const {total_ticks:total,idle_ticks:idle}=cpu;
 const prev=previousCPU;
 if(!Number.isSafeInteger(total)||!Number.isSafeInteger(idle)||idle<0||total<idle){
  previousCPU=null;
  return '未取得读数';
 }
 previousCPU={total,idle,uptime};
 if(!prev||uptime<prev.uptime||uptime-prev.uptime>30)return '采样中…';
 const ticks=total-prev.total,rest=idle-prev.idle;
 if(ticks<=0||rest<0||rest>ticks)return '采样中…';
 return (100*(ticks-rest)/ticks).toFixed(1)+'%';
}
var callQ10CPU=""")
    return replace(text, 'var table=', "fields.push('CPU 使用率',usage(cpu,systeminfo.uptime));\nvar table=")


def radio_view(text):
    text = replace(text, 'function metric(', """function bandWithBW(r){
 if(!r.band_pci)return '未报告';
 if(!Array.isArray(r.carriers)||!r.carriers.length)return r.band_pci;
 const bw=r.carriers.map(c=>Number.isFinite(c?.dl_bw_mhz)&&c.dl_bw_mhz>0?String(c.dl_bw_mhz):'—');
 return r.band_pci+(bw.every(v=>v==='—')?'（带宽未报告）':'（'+bw.join('+')+'MHz）');
}
function metric(""")
    return replace(text, "['频段（PCI）',r.band_pci||'未报告']", "['频段（PCI）（BW）',bandWithBW(r)]")


def apply(root):
    transforms = {RADIO:radio, INCLUDE/'10_system.js':system_view, INCLUDE/'15_q10_radio.js':radio_view}
    pending = {}
    for path, update in transforms.items():
        target = root/path
        if not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(root.resolve()):
            raise ValueError(path)
        pending[target] = update(target.read_text(encoding='utf8'))
    for target, data in pending.items():
        target.write_bytes(data.encode('utf8'))


if __name__ == "__main__":
    apply(Path(sys.argv[1]))
