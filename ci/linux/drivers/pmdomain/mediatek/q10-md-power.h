/* SPDX-License-Identifier: GPL-2.0-only */
/* MT6890 MD1 sequence, scoped to domain 7; every register error aborts. */
static const u32 q10_md_bp[][4] = {
	{0x2a0, 0x2a4, 0x228, BIT(7)},
	{0xb84, 0xb88, 0xb90, BIT(2) | BIT(10)},
	{0xba4, 0xba8, 0xbb0, BIT(6)},
};
static int q10_md_ack(struct scpsys_domain *pd, bool on)
{
	u32 value; int ret;
	/* MD1 is special: STATUS2 bit 0 stays asserted after MD1 power-off.
	 * The vendor MD sequence polls PWR_STATUS only, unlike generic domains.
	 */
	ret = regmap_read_poll_timeout(pd->scpsys->base, pd->data->pwr_sta_offs,
		value, !!(value & pd->data->sta_mask) == on,
		MTK_POLL_DELAY_US, MTK_POLL_TIMEOUT);
	return ret;
}
static int q10_md_power_on(struct scpsys_domain *pd)
{
	u32 control, first, value; int i, ret;
	if (!pd->infracfg) return -ENODEV;
	ret = regmap_read(pd->scpsys->base, pd->data->ctl_offs, &control);
	if (ret) return ret;
	ret = regmap_read(pd->scpsys->base, pd->data->pwr_sta_offs, &first);
	if (ret) return ret;
	if ((first & pd->data->sta_mask) && (control & PWR_RST_B_BIT) &&
	    (control & PWR_ON_BIT)) {
		dev_info(pd->scpsys->dev, "Q10 MD1: keeping LK power state\n");
		return 0;
	}
	ret = regmap_clear_bits(pd->scpsys->base, 0x398, GENMASK(1,0));
	if (ret) return ret;
	ret = regmap_set_bits(pd->scpsys->base, pd->data->ctl_offs, PWR_RST_B_BIT);
	if (ret) return ret;
	ret = regmap_set_bits(pd->scpsys->base, pd->data->ctl_offs, PWR_ON_BIT);
	if (ret) return ret;
	ret = q10_md_ack(pd, true);
	if (ret) return ret;
	for (i = ARRAY_SIZE(q10_md_bp)-1; i >= 0; i--) {
		ret = regmap_write(pd->infracfg, q10_md_bp[i][1], q10_md_bp[i][3]);
		if (ret) return ret;
		ret = regmap_read_poll_timeout(pd->infracfg, q10_md_bp[i][2], value,
			!(value & q10_md_bp[i][3]), MTK_POLL_DELAY_US, MTK_POLL_TIMEOUT);
		if (ret) return ret;
	}
	dev_info(pd->scpsys->dev, "Q10 MD1: power-on complete (primary ACK)\n");
	return 0;
}
static int q10_md_power_off(struct scpsys_domain *pd)
{
	u32 value; int i, ret;
	if (!pd->infracfg) return -ENODEV;
	for (i = 0; i < (int)ARRAY_SIZE(q10_md_bp); i++) {
		ret = regmap_write(pd->infracfg, q10_md_bp[i][0], q10_md_bp[i][3]);
		if (ret) return ret;
		ret = regmap_read_poll_timeout(pd->infracfg, q10_md_bp[i][2], value,
			(value & q10_md_bp[i][3]) == q10_md_bp[i][3],
			MTK_POLL_DELAY_US, MTK_POLL_TIMEOUT);
		if (ret) return ret;
	}
	ret = regmap_clear_bits(pd->scpsys->base, pd->data->ctl_offs, PWR_ON_BIT);
	if (ret) return ret;
	ret = q10_md_ack(pd, false);
	if (ret) return ret;
	ret = regmap_set_bits(pd->scpsys->base, 0x398, GENMASK(1,0));
	if (ret) return ret;
	ret = regmap_clear_bits(pd->scpsys->base, pd->data->ctl_offs, PWR_RST_B_BIT);
	if (!ret) dev_info(pd->scpsys->dev, "Q10 MD1: power-off complete (primary ACK)\n");
	return ret;
}
