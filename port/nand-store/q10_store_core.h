/* SPDX-License-Identifier: GPL-2.0-only */
/* Fixed Q10 physical user_data range, excluding PMT and both global BBTs. */
#define Q10_STORE_START 0x32080000ULL
#define Q10_STORE_END   0x3fe80000ULL
#define Q10_STORE_PAGE 4096U
#define Q10_STORE_BLOCK 262144U
/* Factory IMEI write-permission unlock: modem firmware partitions (md1img A/B).
 * md1img_a offset 0x0d300000 size 0x5000000; md1img_b offset 0x15580000. */
#define Q10_MD1_A_START 0x0d300000ULL
#define Q10_MD1_A_END   0x12300000ULL
#define Q10_MD1_B_START 0x15580000ULL
#define Q10_MD1_B_END   0x1a580000ULL
enum q10_store_operation { Q10_STORE_NONE, Q10_STORE_PROGRAM, Q10_STORE_ERASE };
struct q10_store_context {
 int armed;
 const void *owner;
 unsigned int operation;
 unsigned long long start,end;
};
static inline int q10_store_range(unsigned long long offset,
 unsigned long long length,unsigned int alignment)
{
 unsigned long long end;
 if(!length || !alignment || (offset%alignment) || (length%alignment)) return 0;
 end=offset+length;
 if(offset>=Q10_STORE_START && end<=Q10_STORE_END) return 1;
 if(offset>=Q10_MD1_A_START && end<=Q10_MD1_A_END) return 1;
 if(offset>=Q10_MD1_B_START && end<=Q10_MD1_B_END) return 1;
 return 0;
}
static inline int q10_store_enter(struct q10_store_context *ctx,const void *owner,
 unsigned int operation,unsigned long long offset,unsigned long long length)
{
 unsigned int alignment=operation==Q10_STORE_PROGRAM?Q10_STORE_PAGE:Q10_STORE_BLOCK;
 if(!ctx->armed || ctx->owner || !owner ||
  (operation!=Q10_STORE_PROGRAM && operation!=Q10_STORE_ERASE) ||
  !q10_store_range(offset,length,alignment)) return -EROFS;
 ctx->owner=owner;ctx->operation=operation;ctx->start=offset;ctx->end=offset+length;
 return 0;
}
static inline void q10_store_leave(struct q10_store_context *ctx)
{ ctx->owner=0;ctx->operation=Q10_STORE_NONE;ctx->start=ctx->end=0; }
static inline int q10_store_check(const struct q10_store_context *ctx,const void *owner,
 unsigned int operation,unsigned long long offset,unsigned long long length)
{
 unsigned int alignment=operation==Q10_STORE_PROGRAM?Q10_STORE_PAGE:Q10_STORE_BLOCK;
 return ctx->armed && owner && ctx->owner==owner && ctx->operation==operation &&
  q10_store_range(offset,length,alignment) && offset>=ctx->start &&
  offset<ctx->end && length<=ctx->end-offset;
}
static inline int q10_store_opcode(const struct q10_store_context *ctx,const void *owner,int cmd)
{
 switch(cmd) {
 case 0x00:case 0x05:case 0x30:case 0x31:case 0x32:case 0x3f:
 case 0x70:case 0x78:case 0x90:case 0xe0:case 0xec:case 0xee:case 0xef:case 0xff:
  return 1;
 case 0x80:case 0x10:
  return q10_store_check(ctx,owner,Q10_STORE_PROGRAM,ctx->start,Q10_STORE_PAGE);
 case 0x60:case 0xd0:
  return q10_store_check(ctx,owner,Q10_STORE_ERASE,ctx->start,Q10_STORE_BLOCK);
 default:return 0;
 }
}
