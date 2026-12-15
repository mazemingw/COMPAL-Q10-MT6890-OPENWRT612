/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q10_ECC_ACCOUNT_H
#define Q10_ECC_ACCOUNT_H
static inline void q10_ecc_record(struct nfiecc_status *s, u32 errors, u32 mask)
{
	if (errors == mask) { s->failed++; return; }
	s->corrected += errors;
	if (errors > s->bitflips) s->bitflips = errors;
}

/* Only a hardware-indicated empty page may normalize an ECC-only failure.
 * Transport/time-out failures must survive even when the empty bit is set.
 */
static inline int q10_ecc_finish(struct nfiecc_status *s, bool empty, int ret)
{
	if (empty && (ret >= 0 || ret == -ENANDREAD)) {
		s->corrected = s->failed = s->bitflips = 0;
		return 0;
	}
	if (s->failed && ret >= 0) return -ENANDREAD;
	return ret;
}

static inline void q10_ecc_accumulate(struct nfiecc_status *total,
				     const struct nfiecc_status *page)
{
	total->corrected += page->corrected;
	total->failed += page->failed;
	if (page->bitflips > total->bitflips) total->bitflips = page->bitflips;
}
#endif
