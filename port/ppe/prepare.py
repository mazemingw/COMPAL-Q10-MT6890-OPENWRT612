"""Prepare an isolated, non-release MT6890 Linux 6.12 built-in PPE test kernel."""
from pathlib import Path as P
import shutil, os
root=P.cwd()
dst=root/'out/ppe'
k=P((dst/'tree').read_text().strip())
assert k==P('/dev/shm/q10-ppe-%d-linux-6.12.118'%os.getuid()) and not k.is_symlink()
base=P((root/'out/p20/tree').read_text().strip())
old=root/'out/p13/release_sdk/mtk/ext_kernel-4.19'
med=old/'drivers/misc/mediatek/medmcu'
mt=k/'drivers/misc/mediatek'
w=mt/'q10med'
ppe=k/'drivers/net/q10ppe'
sdk=dst/'sdk'
def copy(src,path):
 path.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(src,path)
def edit(path,a,b):
 s=path.read_text(errors='surrogateescape')
 assert a in s,(path,a)
 path.write_text(s.replace(a,b),errors='surrogateescape')
def append(path,body):
 path.write_text((base/path.relative_to(k)).read_text()+'\n'+body+'\n')
for f in ['linux/soc/mediatek/mtk_tinysys_ipi.h','linux/soc/mediatek/mtk-mbox.h','linux/rpmsg/mtk_rpmsg.h','soc/mediatek/emi.h','memory/mediatek/emi.h']:
 copy(old/'include'/f,k/'include'/f)
for f in (*med.glob('rv33/**/*.[ch]'),*med.glob('include/*.h')):
 copy(f,w/f.relative_to(med))
for f in ['drivers/soc/mediatek/mtk-mbox.c','drivers/soc/mediatek/mtk_tinysys_ipi.c','drivers/rpmsg/mtk_rpmsg.c','drivers/memory/mediatek/emi-mpu.c']:
 copy(sdk/f,w/P(f).name)
copy(old/'include/linux/soc/mediatek/mtk_sip_svc.h',w/'q10_sip.h')
edit(w/'emi-mpu.c','<linux/soc/mediatek/mtk_sip_svc.h>','"q10_sip.h"')
append(mt/'Kconfig','''config MTK_TINYSYS_MEDMCU_SUPPORT
 bool "Q10 MT6890 experimental MEDMCU + PPE (offline)"
 depends on MTK_ECCCI_DRIVER && ARM64 && OF_RESERVED_MEM
 select RPMSG
config MTK_TINYSYS_MEDMCU_RV33_SUPPORT
 def_bool MTK_TINYSYS_MEDMCU_SUPPORT
config HW_NAT
 def_bool MTK_TINYSYS_MEDMCU_SUPPORT''')
append(mt/'Makefile','''subdir-ccflags-$(CONFIG_MTK_TINYSYS_MEDMCU_SUPPORT) += -I$(srctree)/drivers/misc/mediatek/q10med/include
obj-$(CONFIG_MTK_TINYSYS_MEDMCU_SUPPORT) += q10med/''')
(w/'Makefile').write_text('''ccflags-y += -I$(srctree)/$(src)/rv33 -I$(srctree)/drivers/rpmsg -DCONFIG_MTK_IPI -DCONFIG_MTK_MBOX -DCONFIG_MTK_EMI
obj-y += mtk-mbox.o mtk_rpmsg.o mtk_tinysys_ipi.o emi-mpu.o
obj-y += rv33/medmcu_feature_table.o rv33/medmcu_awake.o
obj-y += rv33/v02/medmcu_helper.o rv33/v02/medmcu_excep.o rv33/v02/medmcu_irq.o rv33/v02/medmcu_l1c.o rv33/v02/medmcu_logger.o rv33/v02/medmcu_scpctl.o rv33/v02/medmcu_wrapper_ipi.o
''')
p=root/'out/p14/hnat-check'
for f in p.glob('*.[ch]'):copy(f,ppe/f.name)
copy(p/'ra_nat.h',k/'include/net/ra_nat.h')
append(k/'drivers/net/Makefile','obj-$(CONFIG_HW_NAT) += q10ppe/')
(ppe/'Makefile').write_text((p/'Makefile').read_text().replace('obj-m','obj-y'))
# Kernel 6.12 driver and procfs callbacks
import re
v=w/'rv33/v02'
h=v/'medmcu_helper.c'
for path,fn in [(h,'medmcu_device_remove'),(w/'emi-mpu.c','emimpu_remove')]:
 t=path.read_text()
 part=re.search('static int '+fn+r'\(struct platform_device .*?\n}',t,re.S)[0]
 edit(path,part,part.replace('static int','static void').replace('return 0;','return;'))
for cb in ['scp_ipi_syscore_dbg_suspend','scp_ipi_syscore_dbg_resume']:
 edit(h,cb+'(void)',cb+'(void *unused)')
edit(w/'mtk_rpmsg.c','strlcpy(','strscpy(')
l=v/'medmcu_logger.c'
for name in ['dram','cr_dump']:
 part=re.search('static const struct file_operations '+name+r'_fops.*?\n};',l.read_text(),re.S)[0]
 edit(l,part,re.sub(r'\.(open|read|release|llseek)\b',r'.proc_\1',part.replace('file_operations','proc_ops')).replace('proc_llseek','proc_lseek'))
# Restrict vendor diagnostics to root.
edit(l,' 0, proc_reg_dir,',' 0400, proc_reg_dir,')
with (w/'Makefile').open('a') as f:f.write('ccflags-y += -Dfe_base=q10_med_fe_base\n')
dp=mt/'eccci/hif/ccci_hif_dpmaif.c'
copy(base/dp.relative_to(k),dp)
edit(dp,'EXPORT_SYMBOL_GPL(dpmaif_ipi_rx_request);','/* Private IPI callback, registered locally. */')
exc=v/'medmcu_excep.c'
edit(exc,'aed_common_exception_api("scp", NULL, 0, NULL, 0,\n\t\t\tscp_dump.detail_buff, DB_OPT_DEFAULT);','pr_err("q10-med: %s\\n", scp_dump.detail_buff ?: "SCP exception");')
# Do not expose the vendor debug ioctl or proc controls on a router.
for line in ['ppe_reg_ioctl_handler(dev_hnat);','ppe_unreg_ioctl_handler(dev_hnat);','hnat_debug_proc_init();','hnat_debug_proc_exit();']:
 edit(ppe/'ra_nat.c',line,'/* vendor debug interface omitted */')
text=h.read_text()
start=text.index('if (report_hub_dmd)')
end=text.index('\n}',start)
h.write_text(text[:start]+'/* No vendor DMD service on OpenWrt. Error logged above. */'+text[end:])
# Only the immutable P20 memory map + MT6890 SDK layout are supported.
edit(exc,'scp_dump.detail_buff ?:','(char *)scp_dump.detail_buff ?:')
edit(h,'scp_mem_base_virt = (phys_addr_t)(size_t)ioremap_wc', '''if (scp_mem_size != 0x328700 || scp_mem_base_phys < 0x60000000 ||
	    scp_mem_base_phys > 0x70000000 - scp_mem_size ||
	    !IS_ALIGNED(scp_mem_base_phys, SZ_16M))
		return -EINVAL;
	for (id = 0; id < num; id++)
		accumlate_memory_size += scp_reserve_mblock[id].size;
	if (accumlate_memory_size != scp_mem_size ||
	    scp_reserve_mblock[SCP_A_HNAT_INFO_HOST_MEM_ID].size != 0xb4a0)
		return -EINVAL;
	accumlate_memory_size = 0;
	scp_mem_base_virt = (phys_addr_t)(size_t)ioremap_wc''')
edit(h,'memset((void __iomem *)scp_mem_base_virt,','if (!scp_mem_base_virt) return -ENOMEM;\n\tmemset_io((void __iomem *)scp_mem_base_virt,')
edit(h,'static int __init medmcu_init(void)','static int __init medmcu_init(void)')
edit(h,'if (scp_mem_size == 0) {','if (!of_machine_is_compatible("mediatek,mt6890") || !of_property_read_bool(of_root, "compal,med-lab") || scp_mem_size == 0) {')
edit(h,'medhw_base = ioremap(MTK_MEDHW_BASE,','if (ret) return ret;\n\tmedhw_base = ioremap(MTK_MEDHW_BASE,')
edit(h,'netdev = alloc_etherdev_mqs(','''if (!medhw_base || !fe_base) return -ENOMEM;
	if (dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(32))) return -EIO;
	netdev = alloc_etherdev_mqs(''')
edit(h,'fdma_init(netdev);\n\tmdma_init(netdev);','fdma_init(netdev);\n\tret = mdma_init(netdev);')
edit(h,'//return err;\n\t}', 'return err;\n\t}')
edit(h,'for (i = 0; i < NUM_RX_DESC; i++) {','if (!ei_local->netrx_skb_data[0]) return -ENOMEM;\n\tfor (i = 0; i < NUM_RX_DESC; i++) {')
edit(h,'scp_enable[SCP_A_ID] = 1;', '/* defer enable until all DMA allocations succeed */')
edit(h,'ret = mdma_init(netdev);','ret = mdma_init(netdev);\n\tif (!ret) scp_enable[SCP_A_ID] = 1;')
edit(h,'void set_scp_mpu(void)','static bool q10_mpu_ok;\nvoid set_scp_mpu(void)')
edit(h,'mtk_emimpu_init_region(&md_region, MPU_REGION_ID_SCP_SMEM);','if (!driver_init_done || mtk_emimpu_init_region(&md_region, MPU_REGION_ID_SCP_SMEM)) return;')
edit(h,'mtk_emimpu_free_region(&md_region);','else WRITE_ONCE(q10_mpu_ok, true);\n\tmtk_emimpu_free_region(&md_region);')
edit(h,'late_initcall(medmcu_late_init);','''late_initcall(medmcu_late_init);
bool q10_med_ready(void);
bool q10_med_ready(void)
{
	return READ_ONCE(q10_mpu_ok) && is_scp_ready(SCP_A_ID) &&
		medmcu_hnat_info_host_base_virt;
}
u32 q10_med_host_pa(void);
u32 q10_med_host_pa(void)
{
	return scp_reserve_mblock[SCP_A_HNAT_INFO_HOST_MEM_ID].start_phys;
}''')
# The isolated DTB keeps the stock pinmux, clocks and interrupts for other devices.
import subprocess as sp
def dt(*args):
 return sp.check_output([*map(str,args)]).decode().strip()
d=dst/'q10-med.dtb'
copy(dst/'p20.dtb',d)
assert dt('fdtget',d,'/','model')=='COMPAL CAT Q10'
assert dt('fdtget','-t','x',d,'/reserved-memory/reserve-memory-medmcu_share','size')=='0 328700'
dt('fdtput','-t','i',d,'/','compal,med-lab','1')
node='/ppe@15100000'
dt('fdtput','-c',d,node)
dt('fdtput','-t','s',d,node,'compatible','compal,mt6890-ppe-lab')
ph=dt('fdtget','-t','x',d,'/topckgen@10000000','phandle')
for key,values in [('reg','0 15100000 0 20000'),('interrupts','0 186 4 0 188 4'),('clocks',' '.join(ph+' '+c for c in 'ca cb d3 d4 d5 d6'.split()))]:
 dt('fdtput','-t','x',d,node,key,*values.split())
dt('fdtput','-t','s',d,node,'clock-names','net_sel','med_sel','net_500_sel','med_mcu_sel','wed_mcu_sel','net_2x_sel')
# q10-med is the first bring-up stage. Only this second DT enables PPE flow programming.
copy(d,dst/'q10-ppe-usb.dtb')
dt('fdtput','-t','i',dst/'q10-ppe-usb.dtb',node,'compal,usb-downlink','1')
edit(h,'pr_err("[MEDMCU] core_0 not enable\\n");','return -ENODEV;')
edit(h,'ret = request_irq(scpreg.irq,','if ((int)scpreg.irq <= 0) return -EINVAL;\n\tret = request_irq(scpreg.irq,')
edit(h,'/* create mbox dev */','if (ret) return ret;\n\t/* create mbox dev */')
edit(h,'mtk_mbox_probe(pdev, scp_mbox_info[i].mbdev, i);','if (mtk_mbox_probe(pdev, scp_mbox_info[i].mbdev, i) != MBOX_DONE) return -EIO;')
for name in ['q10-edma.inc','q10-init.inc']:
 copy(root/'port/ppe'/name,ppe/name)
ra=ppe/'ra_nat.c'
def splice(path,beg,end,body):
 t=path.read_text()
 i=t.index(beg)
 j=t.index(end,i+len(beg))
 path.write_text(t[:i]+body+t[j:])
edit(ra,'int32_t ppe_rx_modem_handler(', '#include "q10-edma.inc"\nint32_t ppe_rx_modem_handler(')
splice(ra,'struct MED_HNAT_INFO_HOST *med_dmad;', 'set_rx_if_idx_md(skb, channel);','''struct MED_HNAT_INFO_HOST info;
	if (!qtake(&info)) return 1;
	if (!info.dmad_info1.HOST || info.dmad_info1.PIT_CNT < 2) {
		atomic64_inc(&qnonhost);
		WRITE_ONCE(qactive, false);
		return 1;
	}
	if (info.dmad_info2.BID != skb_idx) {
		atomic64_inc(&qbid);
		WRITE_ONCE(qactive, false);
		return 1;
	}
	if (drop || !skb || !READ_ONCE(qactive) || channel >= 8 ||
	    !IS_SPACE_AVAILABLE_HEAD(skb) || skb_cloned(skb) || skb_shared(skb) ||
	    info.dmad_info1.PPE_ENTRY >= FOE_4TB_SIZ - 1) {
		atomic64_inc(&qskip);
		return 1;
	}
	memset(skb->head, 0, FOE_INFO_LEN);
	FOE_ENTRY_NUM(skb) = info.dmad_info1.PPE_ENTRY;
	FOE_AI(skb) = info.dmad_info1.CRSN;
	FOE_MAGIC_TAG(skb) = FOE_MAGIC_MED;
	FOE_TAG_PROTECT(skb) = TAG_PROTECT;
	FOE_SP(skb) = MDMA_PSE_PORT;
	''')
splice(ra,'static int32_t ppe_init_mod(void)', '/* Set PPE FOE Hash Mode */','''static int ppe_init_mod(struct platform_device *pdev)
{
	hwnat_config_setting();
	fe_feature_setting();
	if (fe_feature & MANUAL_MODE) return -EOPNOTSUPP;
	''')
splice(ra,'/* Get net_device structure of Dest Port */','static void ppe_cleanup_mod(void)', '''ppe_eng_init();
	return 0;
}
#include "q10-init.inc"
''')
t=ra.read_text().split('static void ppe_cleanup_mod(void)')[0]
ra.write_text(t+'\nMODULE_LICENSE("GPL");\n')
cm=ppe/'hnat_common.c'
# The SDK's final else is paired with HNAT_IPV6, so an IPv4-only
# build discarded even successfully populated IPv4 NAPT entries.
start=cm.read_text().index("int32_t ppe_fill_L3_info(")
end=cm.read_text().index("int32_t ppe_fill_L4_info(",start)
block=cm.read_text()[start:end]
needle='\t} else {\n\t\tif ((!IS_IPV4_GRP(entry))'
assert block.count(needle)==1
edit(cm,block,block.replace(needle, '''	} else {
		if (IS_IPV4_HNAPT(entry) && ppe_parse_result->pkt_type == IPV4_HNAPT &&
		    ppe_parse_result->eth_type == htons(ETH_P_IP) &&
		    (ppe_parse_result->iph.protocol == IPPROTO_TCP ||
		     ppe_parse_result->iph.protocol == IPPROTO_UDP))
			return 0;
		if ((!IS_IPV4_GRP(entry))'''))
edit(cm,'entry->bfib1.state = BIND;', 'dma_wmb();\n\tentry->bfib1.state = BIND;')
edit(cm,'\tppe_start_mib_timer();','\tif (fe_feature & PPE_MIB) ppe_start_mib_timer();')
edit(cm,'if (ppe_fill_L3_info(skb, entry, ppe_parse_result)) {','if (ppe_fill_L3_info(skb, entry, ppe_parse_result)) {\n\t\tpr_warn_ratelimited("Q10 PPE: L3 refused\\n");')
edit(cm,'dma_alloc_coherent(NULL, foe_tbl_size,','dma_alloc_coherent(dev, foe_tbl_size,')
edit(cm,'if (dst_port[i] == dev) {','if (dev && dst_port[i] == dev) {')
u=k/'drivers/usb/gadget/function/u_ether.c'
copy(base/u.relative_to(k),u)
edit(u,'/* apply outgoing CDC or RNDIS filters */','''#ifdef CONFIG_HW_NAT
	{
		extern int q10_usb_egress(struct sk_buff *, struct net_device *);
		if (!q10_usb_egress(skb, net)) {
			dev_kfree_skb_any(skb);
			return NETDEV_TX_OK;
		}
	}
#endif
	/* apply outgoing CDC or RNDIS filters */''')
# Lab4: first failure was tx_complete -> dev_kfree_skb_irq_reason,
# before the net_tx_action warnings. Decouple USB DMA from skb lifetime.
def tx_edit(a,b):
 text=u.read_text()
 start=text.index('static void tx_complete(')
 end=text.index('static void eth_start(',start)
 assert text[start:end].count(a)==1,a
 u.write_text(text[:start]+text[start:end].replace(a,b)+text[end:])
tx_edit('struct sk_buff	*skb = req->context;', '''void *data = xchg(&req->context, NULL);
	if (unlikely(!data)) {
		pr_warn_ratelimited("Q10 USB: duplicate TX completion\\n");
		return;
	}''')
tx_edit('dev_kfree_skb_any(skb);\n\t\tbreak;', 'break;')
tx_edit('dev->net->stats.tx_bytes += skb->len;\n\t\tdev_consume_skb_any(skb);\n\t}', '''dev->net->stats.tx_bytes += req->actual;
	}
	req->buf = NULL;
	kfree(data);''')
tx_edit('req->buf = skb->data;\n\treq->context = skb;', '''/* Copy exactly one wrapped frame; reserve the optional ZLP pad. */
	req->buf = kmalloc(length + 1, GFP_ATOMIC);
	if (unlikely(!req->buf || skb_copy_bits(skb, 0, req->buf, length))) {
		kfree(req->buf);
		req->buf = NULL;
		dev_kfree_skb_any(skb);
		goto drop;
	}
	((u8 *)req->buf)[length] = 0;
	req->context = req->buf;
	dev_consume_skb_any(skb);''')
tx_edit('if (retval) {\n\t\tdev_kfree_skb_any(skb);\ndrop:', '''if (retval) {
		kfree(xchg(&req->context, NULL));
		req->buf = NULL;
drop:''')
# Validate the runtime DRAM limits recorded in the original Q10 running DT.
for blob in [d, dst/'q10-ppe-usb.dtb']:
 for key,limit in [('dram_start','40000000'),('dram_end','7fffffff')]:
  dt('fdtput','-t','x',blob,'/emimpu@10226000',key,'0',limit)
edit(w/'emi-mpu.c','free_ap_rg_info:\n','free_ap_rg_info:\n\tglobal_emi_mpu = NULL;\n')
edit(w/'emi-mpu.c','IS_ERR(mpu->emi_cen_base[i])','IS_ERR_OR_NULL(mpu->emi_cen_base[i])')
edit(v/'medmcu_wrapper_ipi.c','irq_status && 1 << scp_mbox_pin_recv[i].pin_index','irq_status & BIT(scp_mbox_pin_recv[i].pin_index)')
edit(h,'scp_workqueue = create_singlethread_workqueue("SCP_WQ");','scp_workqueue = create_singlethread_workqueue("SCP_WQ");\n\tif (!scp_workqueue) return -ENOMEM;')
edit(h,'mtk_ipi_register(&scp_ipidev, IPI_IN_SCP_READY_0,','ret = mtk_ipi_register(&scp_ipidev, IPI_IN_SCP_READY_0,')
edit(h,'NULL, &msg_scp_ready0);','NULL, &msg_scp_ready0);\n\tif (ret) return -EIO;')
edit(h,'unsigned int scp_image_size = *(unsigned int *)data;', 'unsigned int scp_image_size;\n\tif (!data || !len) return -EINVAL;\n\tscp_image_size = *(unsigned int *)data;\n\tif (scp_image_size != SCP_A_TCM_SIZE) { pr_err("Q10 MED: bad TCM size %u\\n", scp_image_size); return -EINVAL; }')
edit(h,'ret = request_irq(scpreg.irq,','ret = devm_request_irq(&pdev->dev, scpreg.irq,')
edit(w/'mtk-mbox.c','ret = request_irq(minfo->irq_num,','ret = devm_request_irq(&pdev->dev, minfo->irq_num,')
for field in ['base','init_base_reg']:
 edit(w/'mtk-mbox.c','if (IS_ERR((void const *) minfo->'+field+'))\n','if (IS_ERR((void const *) minfo->'+field+')) return -ENXIO;\n\t\tif (IS_ERR((void const *) minfo->'+field+'))\n')
edit(w/'mtk_tinysys_ipi.c','ipi_chan_table[index].rpchan = mtk_rpchan;', 'if (!mtk_rpchan) return -ENOMEM;\n\t\tipi_chan_table[index].rpchan = mtk_rpchan;')
edit(w/'mtk_tinysys_ipi.c','ipi_chan_table[index].ipi_stage = UNUSED;', 'if (!ipi_chan_table[index].ept) return -ENOMEM;\n\t\tipi_chan_table[index].ipi_stage = UNUSED;')
edit(dp,'if (ppe_hook_rx_modem) {','if (smp_load_acquire(&ppe_hook_rx_modem)) {')
edit(h,'ret = create_files();','/* No debug sysfs or vendor misc device in this lab build. */\n\tret = 0;')
edit(h,'static int create_files(void)','static int __maybe_unused create_files(void)')

# Validate the firmware's BID against DPMAIF before a tag can follow the skb.
sig='ppe_hook_rx_modem)(struct sk_buff *skb, u8 drop, u8 channel'
for src in [ppe/'hnat_define.h',dp]:
 edit(src,sig+')',sig+', u32 skb_idx)')
edit(ppe/'hook_ext.c','ppe_hook_rx_modem)(struct sk_buff *skb, u32 cpu_reason, u32 foe_entry_num)',sig+', u32 skb_idx)')
edit(ra,'ppe_rx_modem_handler(struct sk_buff *skb, u8 drop, u8 channel)', 'ppe_rx_modem_handler(struct sk_buff *skb, u8 drop, u8 channel, u32 skb_idx)')
for args in ['1, 255','0, rxq->cur_chn_idx']:
 edit(dp,'ppe_hook_rx_modem(new_skb, '+args+')','ppe_hook_rx_modem(new_skb, '+args+', skb_idx)')
# Existing R3 userspace detaches immediately after the last read-only unmount.
# Keep the instance pinned and wait for transient refs. No force, no retry on UBI0.
ubi=k/'drivers/mtd/ubi/build.c'
copy(base/ubi.relative_to(k),ubi)
edit(ubi,'int ubi_detach_mtd_dev(int ubi_num, int anyway)\n{\n\tstruct ubi_device *ubi;', '''#include <linux/delay.h>
int ubi_detach_mtd_dev(int ubi_num, int anyway)
{
	struct ubi_device *ubi;
	int retries = 0;''')
edit(ubi,'\tubi->ref_count -= 1;\n\tif (ubi->ref_count) {','''	if (!anyway && ubi_num > 0 && ubi->ro_mode && ubi->mtd &&
	    ((ubi->mtd->index == 10 && !strcmp(ubi->mtd->name, "protect")) ||
	     (ubi->mtd->index == 11 && !strcmp(ubi->mtd->name, "nvdata")))) {
		while (ubi->ref_count > 1 && retries < 50) {
			spin_unlock(&ubi_devices_lock);
			msleep(20);
			retries++;
			spin_lock(&ubi_devices_lock);
		}
	}
	ubi->ref_count -= 1;
	if (ubi->ref_count) {''')
