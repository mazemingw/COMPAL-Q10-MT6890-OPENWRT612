"""Copy pinned eCCCI/CCMNI sources and apply only the reference API section.

An isolated compile target. No board DT, modem boot or flash action is enabled.
"""
from pathlib import Path
import sys, shutil, hashlib, json
ROOT=Path(__file__).resolve().parents[1]
kernel,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
ref=ROOT/'reference/telstra-5g-modem-2/kernel-port'
source=ref/'backport/drivers/misc/mediatek'
target=kernel/'drivers/misc/mediatek'
assert kernel.resolve()!=ref.resolve() and any(x in str(kernel) for x in ['modem-api','openwrt-modem1','openwrt-modem2','openwrt-modem3','openwrt-store1'])
shutil.copytree(source,target,dirs_exist_ok=True)
# The reference checkout omits this file although its Makefile/API edits use it.
# Restore the GPL source from the already indexed SDK prefix, not a stub.
shutil.copyfile(ROOT/'reference/fg360-sdk-modem/ccci_private_log.c',target/'ccci_util/ccci_private_log.c')
# Normalize a Windows checkout's CRLF before strict API substitutions.
relative_sources=[p.relative_to(source) for p in source.rglob('*') if p.is_file()]
relative_sources.append(Path('ccci_util/ccci_private_log.c'))
for rel in relative_sources:
    p=target/rel;p.write_text(p.read_text(),newline='\n')
for path,marker,addition in [('drivers/misc/Kconfig','drivers/misc/mediatek/Kconfig','source "drivers/misc/mediatek/Kconfig"'),
 ('drivers/misc/Makefile','CONFIG_MTK_CCCI_DEVICES','obj-$(CONFIG_MTK_CCCI_DEVICES) += mediatek/')]:
    p=kernel/path;s=p.read_text()
    if marker not in s:p.write_text(s+'\n'+addition+'\n')
s=(ref/'scripts/apply.py').read_text()
a=s.index('import re as _re',s.index('# 8) eCCCI'))
b=s.index('# 9. PCIe host',a)
api=s[a:b]
exec(compile(api,str(ref/'scripts/apply.py')+':section8','exec'),{'K':kernel,'sys':sys})
# Additional API drift exposed by the real Q10 build, without changing data flow.
p=target/'ccmni/ccmni.c';s=p.read_text()
s=s.replace('void *_eth_hdr, unsigned char *mac_addr, unsigned int packet_type)',
            'void *_eth_hdr, const unsigned char *mac_addr, unsigned int packet_type)')
s=s.replace('ack_qdisc->bstats.packets','(int)u64_stats_read(&ack_qdisc->bstats.packets)')
import re
s=re.sub(r'(?<![A-Za-z_])qdisc->bstats.packets',r'(int)u64_stats_read(&qdisc->bstats.packets)',s)
p.write_text(s)
p=target/'eccci/port/port_ipc.c';s=p.read_text().replace('sec=0x%lx','sec=0x%llx').replace('tv.tv_sec, sys_tz.tz_minuteswest','(unsigned long long)tv.tv_sec, sys_tz.tz_minuteswest');p.write_text(s)
files={rel.as_posix():hashlib.sha256((target/rel).read_bytes()).hexdigest() for rel in relative_sources}
(out/'modem-source-provenance.json').write_text(json.dumps(dict(reference_commit='8adb9009beebac45774d2e63239698423bb44c78',reference_api_section=8,api_section_sha256=hashlib.sha256(api.encode()).hexdigest(),files=files,compile_only=True,modem_hardware_activated=False),indent=2)+'\n')
print('Prepared isolated eCCCI/CCMNI API target:',len(files),'files')
