"""Compile-only checks for FG360 PPE. Never install or load objects from this directory."""
import subprocess, shutil, pathlib, sys
P=pathlib.Path
r=P('/home/ma/q10-kernel612')
k=r/'build/p12-linux-6.12.118'
d=r/'out/p12/sdk/release_sdk/mtk/package/kernel/netsys_driver/nat'
w=r/'out/p12/hnat-port'
w.mkdir(exist_ok=True)
(w/'net').mkdir(exist_ok=True)
for folder in ['hw_nat','foe_hook']:
 for src in (d/folder).glob('*.[ch]'):
  t=src.read_text(errors='surrogateescape')
  if src.name=='hnat_dbg_proc.c':
   t=t.replace('struct file_operations','struct proc_ops').replace('.owner = THIS_MODULE,','')
   for key in ['read','write','llseek','release','open']:t=t.replace('.'+key+' = ','.proc_'+key+' = ')
   t=t.replace('.proc_llseek','.proc_lseek')
  if src.name=='ra_nat.h':
   t=t.replace('((__skb)->vlan_tci & VLAN_TAG_PRESENT)','skb_vlan_tag_present(__skb)').replace('((__skb)->vlan_tci & ~VLAN_TAG_PRESENT)','skb_vlan_tag_get(__skb)')
  if src.name=='hook_ext.c':
   t='#include <linux/dma-map-ops.h>\n'+t.replace('arch_setup_dma_ops(dev, 0, 0, NULL, coherent)','arch_setup_dma_ops(dev, coherent)')
  if src.name=='hwnat_ioctl.c':
   t='#include <linux/vmalloc.h>\n'+t.replace('class_create(THIS_MODULE, "hnat")','class_create("hnat")').replace('.llseek\t\t= no_llseek,','')
  if '#include <net/ra_nat.h>' in t:t=t.replace('#include <net/ra_nat.h>','#include "ra_nat.h"')
  (w/src.name).write_text(t,errors='surrogateescape')
(w/'Makefile').write_text('''obj-m += q10_ppe.o
q10_ppe-y := hook_base.o hook_ext.o ra_nat.o foe_fdb.o util.o hwnat_ioctl.o mcast_tbl.o hnat_dbg_proc.o hnat_common.o
ccflags-y += -I$(src) -I'''+str(d/'include')+''' -DCONFIG_RA_HW_NAT -DCONFIG_RA_NAT_HW -DCONFIG_ARCH_COLGIN -DCONFIG_RA_HW_NAT_TBL_32K -DCONFIG_RA_HW_NAT_HASH3 -DCONFIG_EDMA_RX
''')
with (w/'build.log').open('w') as f:
 result=subprocess.run(['make','-s','-C',k,'ARCH=arm64','CROSS_COMPILE=aarch64-linux-gnu-','M='+str(w),'-j6','modules'],stdout=f,stderr=subprocess.STDOUT)
for line in [x for x in (w/'build.log').read_text().splitlines() if 'error:' in x.lower()][:12]:print(line.replace(str(w),''))
sys.exit(result.returncode)
