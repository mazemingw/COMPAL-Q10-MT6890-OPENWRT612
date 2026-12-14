/* SPDX-License-Identifier: GPL-2.0-only */
/* PCIe0 only: from pinned Telstra MT6890 table/vendor registers.
 * Deferred power-on keeps the existing USB system intact until a PCIe module
 * explicitly requests its domain. No Ethernet or modem domains described.
 */
#include "mtk-pm-domains.h"
static const struct scpsys_domain_data q10_pcie_domains[] = {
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
