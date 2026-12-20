/* SPDX-License-Identifier: GPL-2.0-only */
/* PCIe0 only: from pinned Telstra MT6890 table/vendor registers.
 * Deferred power-on keeps the existing USB system intact until a PCIe module
 * explicitly requests its domain. No Ethernet or modem domains described.
 */
#include "mtk-pm-domains.h"
#define Q10_SCPD_MD BIT(14)
#if Q10_SCPD_MD > 0xffff
#error Q10_MD_domain_capability_does_not_fit_u16
#endif
static const struct scpsys_domain_data q10_pcie_domains[] = {
	[7] = {
		.name = "q10-md1", .sta_mask = BIT(0), .ctl_offs = 0x300,
		.pwr_sta_offs = 0x16c, .pwr_sta2nd_offs = 0x170,
		.caps = Q10_SCPD_MD | MTK_SCPD_KEEP_DEFAULT_OFF | MTK_SCPD_ACTIVE_WAKEUP,
	},
	[1] = {
		.name = "q10-pcie0-mac", .sta_mask = BIT(12), .ctl_offs = 0x330,
		.pwr_sta_offs = 0x16c, .pwr_sta2nd_offs = 0x170,
		.sram_pdn_bits = BIT(8), .sram_pdn_ack_bits = BIT(12),
		.caps = MTK_SCPD_KEEP_DEFAULT_OFF,
	},
	[17] = {
		.name = "q10-pcie0-phy", .sta_mask = BIT(3), .ctl_offs = 0x30c,
		.pwr_sta_offs = 0x16c, .pwr_sta2nd_offs = 0x170,
		.caps = MTK_SCPD_KEEP_DEFAULT_OFF,
	},
};
static const struct scpsys_soc_data q10_pcie_scpsys_data = {
	.domains_data = q10_pcie_domains, .num_domains = ARRAY_SIZE(q10_pcie_domains),
};
