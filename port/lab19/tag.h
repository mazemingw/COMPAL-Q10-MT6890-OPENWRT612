/* SPDX-License-Identifier: GPL-2.0-only */
/* hw_nat.ko ppe_rx_modem_handler: entry[14:0], CRSN[22:18], SPORT[29:26],
 * magic at byte 4, IF_IDX in byte 9 bits [7:2], protection at 10..11.
 * Don't use head/tail padding as storage across Linux networking layers. */
#define Q19_MODEM_BASE 40
static bool q19_attach(struct sk_buff *skb, u32 key, u8 reason, u8 channel)
{
	struct dmad_rx_descinfo4 *tag;
	BUILD_BUG_ON(sizeof(*tag) != 12 || FOE_INFO_LEN != 12);
	BUILD_BUG_ON(sizeof(struct foe_entry) != 96);
	BUILD_BUG_ON(offsetof(struct _ipv4_hnapt, rxif_idx) != 92);
	BUILD_BUG_ON(MDMA_PSE_PORT != 10 || TAG_PROTECT != 0x6789);
	if (!skb || skb_shared(skb) || key >= FOE_4TB_SIZ - 1 ||
	    reason > 31 || channel >= 8)
		return false;
	tag = skb_ext_add(skb, SKB_EXT_Q10_PPE);
	if (!tag) return false;
	memset(tag, 0, sizeof(*tag));
	tag->foe_entry_num = key;
	tag->CRSN = reason;
	tag->SPORT = MDMA_PSE_PORT;
	tag->IF = FOE_MAGIC_MED;
	tag->IF_IDX = Q19_MODEM_BASE + channel;
	tag->MAGIC_TAG_PROTECT = TAG_PROTECT;
	return true;
}

static const struct dmad_rx_descinfo4 *q19_get(const struct sk_buff *skb)
{
	const struct dmad_rx_descinfo4 *tag = skb_ext_find(skb, SKB_EXT_Q10_PPE);
	if (!tag || tag->ALG || tag->SPORT != MDMA_PSE_PORT ||
	    tag->IF != FOE_MAGIC_MED || tag->MAGIC_TAG_PROTECT != TAG_PROTECT ||
	    tag->foe_entry_num >= FOE_4TB_SIZ - 1 ||
	    tag->IF_IDX < Q19_MODEM_BASE || tag->IF_IDX >= Q19_MODEM_BASE + 8)
		return NULL;
	return tag;
}
