/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q10_DEVINFO_H
#define Q10_DEVINFO_H
/* LK uses little-endian u32 words, including the count prefix. */
static inline int q10_devinfo_validate(const u8 *data, size_t len, size_t *bytes)
{
	u32 count;
	if (!data || len < 4) return -EINVAL;
	count = (u32)data[0] | (u32)data[1] << 8 |
		(u32)data[2] << 16 | (u32)data[3] << 24;
	if (!count || count > 300 || len != 4 + (size_t)count * 4)
		return -EINVAL;
	*bytes = (size_t)count * 4;
	return 0;
}
static inline int q10_devinfo_copy(const u8 *data, size_t size,
				  unsigned int offset, void *dest, size_t bytes)
{
	if (offset > size || bytes > size - offset) return -EINVAL;
	memcpy(dest, data + offset, bytes);
	return 0;
}
#endif
