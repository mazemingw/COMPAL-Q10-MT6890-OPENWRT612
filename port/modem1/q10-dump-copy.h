/* SPDX-License-Identifier: GPL-2.0-only */
/* Device mappings must never reach the ordinary, vectorized memcpy source. */
static void q10_dump_copy(void *destination, const void *source, size_t length)
{
 u8 *to = destination;
 const u8 __iomem *from = (const u8 __iomem *)source;
 while (length && ((unsigned long)from & 3)) {
  *to++ = readb(from++); length--;
 }
 while (length >= 4) {
  u32 value = readl(from);
  memcpy(to, &value, 4);
  to += 4; from += 4; length -= 4;
 }
 while (length--) *to++ = readb(from++);
}
