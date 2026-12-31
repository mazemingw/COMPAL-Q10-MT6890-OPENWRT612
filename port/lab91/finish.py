"""Merge the SIM diagnostics, direct USB roles, early services and matching ABI."""
from pathlib import Path
import sys, shutil
src=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
o='www/luci-static/resources/view/q10/overview.js'
old=(root/o).read_text()
new=(src.parent/'lab73-compat/overview.js').read_text()
start="  var root=q.page('基带与USB'"
end="   q.panel('网络接口'"
new=new[:new.index(start)]+old[old.index('  const readSIM='):old.index(end)]+new[new.index(end):]
new=new.replace('Lab73 直供','P16 直供').replace('Q10-SIM-Lab86-', 'Q10-SIM-Lab91-')
new=new.replace('尚未确认电池状态，暂不提供主机选项。','电池或温度信号未确认。温度未知时不主动请求快充，充电状态由芯片决定。')
new=new.replace("    else if(legacy){",'''    else if(direct&&field('compat')==='lab37'&&field('supply_ok')==='1')state='直供输入已验证 9 V';
    else if(legacy){''')
new=new.replace('Lab37 无干预直供实验，严禁接电池。','Lab37 9V直供电-官方+5.4。严禁接电池。按官方和 5.4 策略确认无电池，再识别专用充电口。').replace('P16 直供电版仅限无电池单板。','P16 5V直供电-余量供电。仅限无电池单板，沿用 4.19 低电流判断，按供电能力留出余量，不申请升压。CPU 调频最高 937 MHz。')
new=new.replace('不请求快充或开启反向供电','扩展坞仅允许外部 5 V，不开启反向供电')
assert "直供输入已验证" in new
assert "sim_diag" in new and 'sink_host' in new and 'dock' in new
(root/o).write_text(new)
def edit(path,a,b):
    f=root/path
    s=f.read_text()
    assert a in s,(path,a)
    f.write_text(s.replace(a,b))
services='etc/init.d/q10-services'
s=(root/services).read_text()
a=s.index(' if grep -qsx profile=p16')
b=s.index(' procd_open_instance supply',a)
edit(services,s[a:b],''' if ! grep -qsx profile=p16 /sys/bus/i2c/devices/4-005b/q10_power/port;then
''')
# A stale service or a manual invocation cannot compete with probe.
(root/'usr/sbin/q10-charge-p16').write_text('#!/bin/sh\n# Direct input belongs exclusively to the kernel.\nexit 0\n')
# Direct boards may start the radio on a confirmed 5 V fallback.
gate='usr/sbin/q10-wait-power'
edit(gate,' present=-1',' present=-1; profile=; base=0; compat=; mv=0')
edit(gate,'presence) present=$v;;',
     'profile) profile=$v;; compat) compat=$v;; base_ok) base=$v;; sink_mv) mv=$v;; presence) present=$v;;')
edit(gate,' if [ "$present" = 1 ];then echo battery;exit 0;fi',""" if [ "$profile" = p16 ];then
  if [ "$base" = 1 ] && [ "$present" = 0 ];then
   if [ "$ok" = 1 ];then echo verified-9v;exit 0;fi
   if [ "$mv" -ge 4500 ] && [ "$mv" -le 5500 ] && { [ "$compat" = lab73 ] || [ "$n" -ge 3 ]; };then
    echo base-5v;exit 0
   fi
  fi
  if [ "$n" -ge 8 ];then echo direct-unconfirmed;exit 0;fi
  n=$((n+1));sleep 1;continue
 fi
 if [ "$present" = 1 ];then echo battery;exit 0;fi""")
abi='6.12.118-q10-openwrt-nvmex-P20-Lab89'
for name in ('q10-modem-ram-start','q10-modem-ram-setup','q10-provision','q10-usb-up',
             'q10-modem-devices-bind','q10-wifi-cell-up','q10-modem-pmic-probe',
             'q10-modem-probe','q10-wifi-probe'):
    edit('usr/sbin/'+name,'nvmex-P20-Lab89','nvmex-P20-Lab91')
abi91=abi.removesuffix('89')+'91'
for name in ('lib/q10/kernelrelease','etc/q10-build.json'):
    edit(name,abi,abi91)
(root/'lib/modules'/abi).rename(root/'lib/modules'/(abi91))
for mod in (root/'lib/q10').glob('*.ko'):
    assert (root/'lib/modules'/(abi91)/mod.name).samefile(mod)
web='www/luci-static/resources/'
for name in ('usr/libexec/rpcd/q10','usr/sbin/q10-ports'):
    edit(name,'system_lab Lab89','system_lab Lab91')
system=web+'view/status/include/10_system.js'
edit(system,"(build.system_lab?build.system_lab+' · ':'')+","")
assert "build.system_lab" not in (root/system).read_text()
edit(web+'q10-feedback.js','Lab89','Lab91')
edit(web+'view/q10/about.js','P20-Lab89','P20-Lab91')
edit(web+'view/q10/about.js','L89 内部验证版','L91 内部验证版')
radio='usr/lib/q10/q10-radio.lua'
edit(radio,' or r.gauge_soc)',')')
edit(radio,'; if r.gauge_soc and r.gauge_soc>=0 and r.gauge_soc<=100 then r.percent=r.gauge_soc;r.percent_estimated=false end','')
edit('usr/sbin/q10-dvfs','insmod /lib/q10/q10_dvfs.ko ceiling=15',\
     """ceiling=15
if [ "$(cat /proc/device-tree/i2c@11c44000/charger@5b/compatible 2>/dev/null)" = compal,q10-rt9467-p16legacy ];then ceiling=5;fi
insmod /lib/q10/q10_dvfs.ko ceiling="$ceiling" """.rstrip())
shutil.copyfile(src/'zero.lua',root/'usr/lib/q10/zero.lua')
rpc='usr/libexec/rpcd/q10'
edit(rpc,'"power_history":{}','"power_zero":{"part":0},"power_history":{}')
edit(rpc,' power_history) snapshot', ' power_zero) exec lua /usr/lib/q10/zero.lua;;\n power_history) snapshot')
edit('usr/share/rpcd/acl.d/luci-app-q10.json','"power_history",','"power_history", "power_zero",')
power=web+'view/q10/power.js'
anchor=" return q.page('供电管理',[\n"
edit(power,anchor,(src/'zero.js').read_text()+anchor)
edit(power,"  q.panel('实时供电',", "  q.panel('0% 电压记录',[zeroNote,q.tools([zeroButton])]),\n  q.panel('实时供电',")
print('PASS Lab91 system, services and SIM merge')

# Keep Lab89's lighter Wi-Fi sampler. Restore just the bounded event hooks.
watch='usr/libexec/q10-wifi-watch'
oldwatch=(src.parent/'lab84/q10-wifi-watch').read_text()
hooks=oldwatch[oldwatch.index('persist() {'):oldwatch.index('umask 077')]
hooks=hooks.replace('  refresh=$((now+30))',"""  refresh=$((now+30))
  if [ "$now" -ge "$power_next" ] && grep -qs '^flash_active=1 ' "$dir/flash"; then
   persist power
   power_next=$((now+60))
  fi""")
edit('usr/libexec/rpcd/q10-uplink-probe', '    } > "$dir/latest.new" && mv -f "$dir/latest.new" "$dir/latest"', '''    } > "$dir/latest.new" && mv -f "$dir/latest.new" "$dir/latest"
    /usr/sbin/q10-diag ppe >/dev/null 2>&1 || :''')
edit(watch,'umask 077',hooks+'umask 077')
edit(watch,'tries=0; next=0; rows=100\n','tries=0; next=0; rows=100; previous=0; refresh=0; hard_next=0; load_next=0; last_unplug=0; usb_next=0; power_next=0\n')
edit(watch,' cp "$dir/timeline" "$dir/incident-$tries"\n',' cp "$dir/timeline" "$dir/incident-$tries"\n persist wifi\n')
edit(watch,' else reset; fi\ndone',' else reset; fi\n checkpoint\ndone')
cell='usr/libexec/q10-cell-watch'
edit(cell,'then log_event requested;else log_event failed;fi\n','then log_event requested;else log_event failed;fi\n /usr/sbin/q10-diag cell >/dev/null 2>&1 || :\n')
shutil.copyfile(src/'diag.lua',root/'usr/lib/q10/diag.lua')
edit(rpc,'"power_zero":{"part":0}', '"power_diag":{"part":0},"power_zero":{"part":0}')
edit(rpc,' power_zero) exec', ' power_diag) exec lua /usr/lib/q10/diag.lua;;\n power_zero) exec')
edit('usr/share/rpcd/acl.d/luci-app-q10.json','"power_zero",','"power_diag", "power_zero",')
edit(power,' render(c){\n',' render(c){\n'+(src/'diag.js').read_text())
edit(power,'[q.note(policy+usb),text])]', '[q.note(policy+usb),text]),diagPanel]')
edit(power,"  q.panel('0% 电压记录',","  diagPanel,\n  q.panel('0% 电压记录',")
print('PASS Lab91 timed diagnostics, event hooks and direct power export')
