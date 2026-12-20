/******************************************************************************
 *
 * This file is provided under a dual license.  When you use or
 * distribute this software, you may choose to be licensed under
 * version 2 of the GNU General Public License ("GPLv2 License")
 * or BSD License.
 *
 * GPLv2 License
 *
 * Copyright(C) 2017 MediaTek Inc.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of version 2 of the GNU General Public License as
 * published by the Free Software Foundation.
 *
 * This program is distributed in the hope that it will be useful, but
 * WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See http://www.gnu.org/licenses/gpl-2.0.html for more details.
 *
 * BSD LICENSE
 *
 * Copyright(C) 2017 MediaTek Inc. All rights reserved.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions
 * are met:
 *
 *  * Redistributions of source code must retain the above copyright
 *    notice, this list of conditions and the following disclaimer.
 *  * Redistributions in binary form must reproduce the above copyright
 *    notice, this list of conditions and the following disclaimer in
 *    the documentation and/or other materials provided with the
 *    distribution.
 *  * Neither the name of the copyright holder nor the names of its
 *    contributors may be used to endorse or promote products derived
 *    from this software without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
 * "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
 * LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
 * A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
 * HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
 * SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
 * LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
 * DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
 * THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
 * (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
 * OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 *
 *****************************************************************************/

#include <linux/version.h>
#include <linux/module.h>
#include <linux/skbuff.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/if_vlan.h>
#include <net/ipv6.h>
#include <net/ip.h>
#include <linux/if_pppox.h>
#include <linux/ppp_defs.h>
#include <linux/pci.h>
#include <linux/errno.h>
#include <linux/inetdevice.h>
#include <net/rtnetlink.h>
#include <net/netevent.h>
#include <linux/platform_device.h>
#include <linux/timer.h>
#include "ra_nat.h"
#include "foe_fdb.h"
#include "frame_engine.h"
#include "util.h"
#include "hnat_ioctl.h"
#include "hnat_define.h"
#include "hnat_config.h"
#include "hnat_dbg_proc.h"
#include "hnat_common.h"

struct timer_list hwnat_clear_entry_timer;
//struct timer_list hnat_reset_timestamp_timer;
unsigned int hnat_chip_name;
EXPORT_SYMBOL(hnat_chip_name);
unsigned int fe_feature;
EXPORT_SYMBOL(fe_feature);
void __iomem *fe_base;
void __iomem *med_base;
extern u32 rndis_mod;
extern u32 rndis_bind_count;

void set_rx_if_idx_md(struct sk_buff *skb, u8 channel)
{
	FOE_IF_IDX(skb) = channel + 40;
}

void set_rx_if_idx(struct sk_buff *skb)
{
	u8 i, match;

	match = 0;
	for (i = 0; i < 16; i++) {
		if (dst_port[i] == skb->dev) {
			FOE_IF_IDX(skb) = i;
			match = 1;
			//if (debug_level >= 7)
			//	pr_info("%s : Interface=%s, i=%x\n", __func__, skb->dev->name, i);
			break;
		}
	}
	if (match == 0)
		FOE_IF_IDX(skb) = 0xf;
}
#if(0)
static void hwnat_clear_entry(struct timer_list *t)
{
	pr_info("HW_NAT work normally\n");
	reg_modify_bits(PPE_FOE_CFG, FWD_CPU_BUILD_ENTRY, 4, 2);
	/* del_timer_sync(&hwnat_clear_entry_timer); */
}
#endif
#include "mcast_tbl.h"

/*#include "../../../drivers/net/raeth/ra_ioctl.h"*/

/* #define DSCP_REMARK_TEST */
/* #define PREBIND_TEST */
#define DD \
{\
pr_info("%s %d\n", __func__, __LINE__); \
}
#if(0)
static void hnat_reset_timestamp(unsigned long data)
{
	struct foe_entry *entry;
	int hash_index;

	reg_modify_bits(PPE_FOE_CFG, DFL_FOE_TCP_AGE, 9, 0);
	reg_modify_bits(PPE_FOE_CFG, DFL_FOE_UDP_AGE, 10, 0);
	reg_write(FOE_TS, 0);
	for (hash_index = 0; hash_index < FOE_4TB_SIZ; hash_index++) {
		entry = &ppe_foe_base[hash_index];
		if (entry->bfib1.state == BIND)
			entry->ipv4_hnapt.udib1.time_stamp = 0;
	}

	reg_modify_bits(PPE_FOE_CFG, DFL_FOE_TCP_AGE, 9, 1);
	reg_modify_bits(PPE_FOE_CFG, DFL_FOE_UDP_AGE, 10, 1);
	mod_timer(&hnat_reset_timestamp_timer, jiffies + 14400 * HZ);
}

void foe_clear_entry(struct neighbour *neigh)
{
	int hash_index, clear;
	struct foe_entry *entry;
	u32 *daddr = (u32 *)neigh->primary_key;
	const u8 *addrtmp;
	u8 mac0, mac1, mac2, mac3, mac4, mac5;
	u32 dip;

	dip = (u32)(*daddr);
	clear = 0;
	addrtmp = neigh->ha;
	mac0 = (u8)(*addrtmp);
	mac1 = (u8)(*(addrtmp + 1));
	mac2 = (u8)(*(addrtmp + 2));
	mac3 = (u8)(*(addrtmp + 3));
	mac4 = (u8)(*(addrtmp + 4));
	mac5 = (u8)(*(addrtmp + 5));

	for (hash_index = 0; hash_index < FOE_4TB_SIZ; hash_index++) {
		entry = &ppe_foe_base[hash_index];
		if (entry->bfib1.state == BIND) {
			/*pr_info("before old mac= %x:%x:%x:%x:%x:%x, new_dip=%x\n",*/
			/*	entry->ipv4_hnapt.dmac_hi[3],*/
			/*	entry->ipv4_hnapt.dmac_hi[2],*/
			/*	entry->ipv4_hnapt.dmac_hi[1],*/
			/*	entry->ipv4_hnapt.dmac_hi[0],*/
			/*	entry->ipv4_hnapt.dmac_lo[1],*/
			/*	entry->ipv4_hnapt.dmac_lo[0], entry->ipv4_hnapt.new_dip);*/
			if (entry->ipv4_hnapt.new_dip == ntohl(dip)) {
				if ((entry->ipv4_hnapt.dmac_hi[3] != mac0) ||
				    (entry->ipv4_hnapt.dmac_hi[2] != mac1) ||
				    (entry->ipv4_hnapt.dmac_hi[1] != mac2) ||
				    (entry->ipv4_hnapt.dmac_hi[0] != mac3) ||
				    (entry->ipv4_hnapt.dmac_lo[1] != mac4) ||
				    (entry->ipv4_hnapt.dmac_lo[0] != mac5)) {
					pr_info("%s: state=%d\n", __func__, neigh->nud_state);
					reg_modify_bits(PPE_FOE_CFG, ONLY_FWD_CPU, 4, 2);

					entry->ipv4_hnapt.udib1.state = INVALID;
					entry->ipv4_hnapt.udib1.time_stamp = reg_read(FOE_TS) & 0xFF;
					ppe_set_cache_ebl();
					mod_timer(&hwnat_clear_entry_timer, jiffies + 3 * HZ);

					pr_info("delete old entry: dip =%x\n", ntohl(dip));

					pr_info("old mac= %x:%x:%x:%x:%x:%x, dip=%x\n",
						entry->ipv4_hnapt.dmac_hi[3],
						entry->ipv4_hnapt.dmac_hi[2],
						entry->ipv4_hnapt.dmac_hi[1],
						entry->ipv4_hnapt.dmac_hi[0],
						entry->ipv4_hnapt.dmac_lo[1],
						entry->ipv4_hnapt.dmac_lo[0],
						ntohl(dip));
					pr_info("new mac= %x:%x:%x:%x:%x:%x, dip=%x\n",
						mac0, mac1, mac2, mac3, mac4, mac5, ntohl(dip));
				}
			}
		}
	}
}

static int wh2_netevent_handler(struct notifier_block *unused,
				unsigned long event, void *ptr)
{
	struct net_device *dev = NULL;
	struct neighbour *neigh = NULL;

	switch (event) {
	case NETEVENT_NEIGH_UPDATE:
		neigh = ptr;
		dev = neigh->dev;
		if (dev)
			foe_clear_entry(neigh);
		break;
	}

	return NOTIFY_DONE;
}

static struct notifier_block hnat_netevent_nb __read_mostly = {
	.notifier_call = wh2_netevent_handler,
};
#endif
int32_t ppe_tx_modem_handler(struct sk_buff *skb, u32 net_type, u32 channel_id)
{
	struct foe_entry *entry;
	int ret;

	FOE_MINFO_NTYPE(skb) = net_type;
	FOE_MINFO_CHID(skb) = channel_id;

	ret = check_whitelist(skb);

	if (ret)
		return 1;

	ret = check_entry_region(skb);

	if (ret)
		return 1;

#if defined(CONFIG_ARCH_COLGIN)
	//decide which ppe0/ppe1
	entry = decide_which_ppe(skb);

#else
	entry = &ppe_foe_base[FOE_ENTRY_NUM(skb)];
#endif

	ret = tx_cpu_handler_modem(skb, entry, MDMA_PSE_PORT);

	return ret;
}

extern void __iomem *medmcu_hnat_info_host_base_virt;
#include "q10-edma.inc"
int32_t ppe_rx_modem_handler(struct sk_buff *skb, u8 drop, u8 channel, u32 skb_idx)
{
	u8 reason;
	struct MED_HNAT_INFO_HOST info;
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
	reason = info.dmad_info1.CRSN;
	if (drop || !skb || !smp_load_acquire(&qactive) || channel >= 8 ||
	    info.dmad_info1.PPE_ENTRY >= FOE_4TB_SIZ - 1) {
		atomic64_inc(&qskip);
		return 1;
	}
	if (reason == HIT_UNBIND_RATE_REACH) {
		if (qpaused()) return 1;
		atomic64_inc(&q19_rate);
	} else if (reason != HIT_BIND_KEEPALIVE_DUP_OLD_HDR &&
		   reason != HIT_BIND_KEEPALIVE_MC_NEW_HDR) return 1;
	if (!q19_attach(skb, info.dmad_info1.PPE_ENTRY, reason, channel))
		atomic64_inc(&q19_nomem);
	else if (reason == HIT_UNBIND_RATE_REACH) atomic64_inc(&q19_tag);
	return 1;
}

int32_t ppe_tx_rndis_handler(struct sk_buff *skb)
{
	struct foe_entry *entry;
	int ret;

	if (debug_level >= 10)
		pr_info("%s, FOE_AI(skb):0x%x, FOE_SP(skb):%d\n", __func__, FOE_AI(skb), FOE_SP(skb));
	ret = check_whitelist(skb);

	if (ret)
		return 1;

	ret = check_entry_region(skb);

	if (ret)
		return 1;

#if defined(CONFIG_ARCH_COLGIN)
	//decide which ppe0/ppe1
	entry = decide_which_ppe(skb);

#else
	entry = &ppe_foe_base[FOE_ENTRY_NUM(skb)];
#endif

	ret = tx_cpu_handler_rndis(skb, entry, ADMA_PSE_PORT);

	return ret;
}

int32_t ppe_rx_rndis_handler(struct sk_buff *skb)
{
	int ret;

	set_rx_if_idx(skb);
	FOE_ALG(skb) = 0;
	ret = rx_cpu_handler_rndis(skb);
	return ret;
}



int32_t ppe_tx_wifi_handler(struct sk_buff *skb, int gmac_no)
{
	struct foe_entry *entry;
	int ret;

	if (debug_level >= 10)
		pr_info("%s, FOE_AI(skb):0x%x, FOE_SP(skb):%d, gmac_no:%d\n", __func__, FOE_AI(skb), FOE_SP(skb), gmac_no);
	ret = check_whitelist(skb);

	if (ret)
		return 1;

	ret = check_entry_region(skb);

	if (ret)
		return 1;

#if defined(CONFIG_ARCH_COLGIN)
	//decide which ppe0/ppe1
	entry = decide_which_ppe(skb);

#else
	entry = &ppe_foe_base[FOE_ENTRY_NUM(skb)];
#endif

	ret = tx_cpu_handler_wifi(skb, entry, gmac_no);

	if(debug_level >= 10)
		pr_info("%s end, FOE_AI(skb):0x%x, FOE_SP(skb):%d, gmac_no:%d\n", __func__, FOE_AI(skb), FOE_SP(skb), gmac_no);


	return ret;
}

int32_t ppe_rx_wifi_handler(struct sk_buff *skb)
{
	int ret;

	foe_format_create(skb);
	rx_debug_log(skb);
	set_rx_if_idx(skb);
	FOE_ALG(skb) = 0;
	ret = rx_cpu_handler_wifi(skb);
	return ret;
}

int32_t ppe_tx_eth_handler(struct sk_buff *skb, int gmac_no)
{
	struct foe_entry *entry;
	int ret;

	ret = check_whitelist(skb);

	if (ret)
		return 1;
	ret = check_entry_region(skb);

	if (ret)
		return 1;

#if defined(CONFIG_ARCH_COLGIN)
	//decide which ppe0/ppe1
	entry = decide_which_ppe(skb);

#else
	entry = &ppe_foe_base[FOE_ENTRY_NUM(skb)];
#endif

	ret = tx_cpu_handler_eth(skb, entry, gmac_no);

	if (debug_level >= 10)
		pr_notice("%s, end, ret:%d\n", __func__, ret);

	return ret;
}

int32_t ppe_rx_eth_handler(struct sk_buff *skb)
{
	int ret;
	if (debug_level >= 10)
		pr_info("%s, FOE_AI(skb):0x%x, FOE_SP(skb):%d\n", __func__, FOE_AI(skb), FOE_SP(skb));

	foe_format_create(skb);
	//FOE_INFO_DUMP(skb);
	FOE_ALG(skb) = 0;
	rx_debug_log(skb);
	set_rx_if_idx(skb);
	ret = rx_cpu_handler_eth(skb);

	if (debug_level >= 10)
		pr_info("%s end, ret:%d\n", __func__, ret);

	return ret;
}

int32_t ppe_tx_ext_handler(struct sk_buff *skb, int gmac_no)
{
	struct foe_entry *entry;
	int ret;

	ret = check_whitelist(skb);

	if (ret)
		return 1;

	ret = check_entry_region(skb);

	if (ret)
		return 1;

#if defined(CONFIG_ARCH_COLGIN)
	//decide which ppe0/ppe1
	entry = decide_which_ppe(skb);

#else
	entry = &ppe_foe_base[FOE_ENTRY_NUM(skb)];
#endif

	ret = tx_cpu_handler_ext(skb, entry, gmac_no);

	return ret;

}

int32_t ppe_rx_ext_handler(struct sk_buff *skb)
{
	int ret;

	if (debug_level >= 10)
		pr_info("%s, FOE_AI(skb):%x\n", __func__, FOE_AI(skb));
	set_rx_if_idx(skb);
	ret = rx_cpu_handler_ext(skb);
	return ret;
}

void ppe_modify_hook(bool clear, unsigned char hook_id, int dir) {

	pr_info("ppe_modify_hook, clear = %d, hook_id = %d, dir=%d\n", clear, hook_id, dir);

	if (hook_id == HWNAT_HOOK_ID_ETH) {

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_RX)
			ppe_hook_rx_eth = clear ? NULL : ppe_rx_eth_handler;

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_TX)
			ppe_hook_tx_eth = clear ? NULL : ppe_tx_eth_handler;

	} else if (hook_id == HWNAT_HOOK_ID_WIFI) {

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_RX) {
			ppe_hook_rx_wifi = clear ? NULL : ppe_rx_wifi_handler;
			ra_sw_nat_hook_rx = clear ? NULL : ppe_rx_wifi_handler;
		}

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_TX) {
			ppe_hook_tx_wifi = clear ? NULL : ppe_tx_wifi_handler;
			ra_sw_nat_hook_tx = clear ? NULL : ppe_tx_wifi_handler;
		}
	} else if (hook_id == HWNAT_HOOK_ID_MODEM) {

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_RX)
			ppe_hook_rx_modem = clear ? NULL : ppe_rx_modem_handler;

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_TX)
			ppe_hook_tx_modem = clear ? NULL : ppe_tx_modem_handler;


	} else if (hook_id == HWNAT_HOOK_ID_RNDIS) {

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_RX)
			ppe_hook_rx_rndis = clear ? NULL : ppe_rx_rndis_handler;

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_TX)
			ppe_hook_tx_rndis = clear ? NULL : ppe_tx_rndis_handler;

	} else if (hook_id == HWNAT_HOOK_ID_EXT) {

		if (dir == HWNAT_DIR_ID_ALL || dir == HWNAT_DIR_ID_RX)
			ppe_hook_rx_ext = clear ? NULL : ppe_rx_ext_handler;

		ppe_hook_tx_ext = NULL;
	}

	pr_notice("****************************************\n");
	pr_notice("[0] ETH_RX is %p, ETH_TX is %p\n",
			ppe_hook_rx_eth, ppe_hook_tx_eth);
	pr_notice("[1] MD_RX is %p,MD_TX is %p\n",
			ppe_hook_rx_modem, ppe_hook_tx_modem);
	pr_notice("[2] WIFI_RX is %p, WIFI_TX is %p\n",
			ra_sw_nat_hook_rx, ra_sw_nat_hook_tx);
	pr_notice("[2] WIFI_RX is %p, WIFI_TX is %p\n",
			ppe_hook_rx_wifi, ppe_hook_tx_wifi);
	pr_notice("[3] RNDIS_RX is %p, RNDIS_TX is %p\n",
			ppe_hook_rx_rndis, ppe_hook_tx_rndis);
	pr_notice("[4] EXT_RX is %p, EXT_TX_HOOK is %p\n",
			ppe_hook_rx_ext, ppe_hook_tx_ext);
	pr_notice("****************************************\n");

}
dev_t dev_hnat;
static int ppe_init_mod(struct platform_device *pdev)
{
	hwnat_config_setting();
	fe_feature_setting();
	if (fe_feature & MANUAL_MODE) return -EOPNOTSUPP;
	/* Set PPE FOE Hash Mode */
	if (!ppe_setfoe_hash_mode(DFL_FOE_HASH_MODE, &pdev->dev)) {
		pr_info("PPE0 memory allocation failed\n");
		return -ENOMEM;	/* memory allocation failed */
	}

#if defined(CONFIG_ARCH_COLGIN)
	/* Set PPE FOE Hash Mode */
	if (!ppe1_setfoe_hash_mode(DFL_FOE_HASH_MODE, &pdev->dev)) {
		pr_info("PPE1 memory allocation failed\n");
		return -ENOMEM;	/* memory allocation failed */
	}
#endif
	ppe_eng_init();
	return 0;
}
#include "q10-init.inc"

MODULE_LICENSE("GPL");
