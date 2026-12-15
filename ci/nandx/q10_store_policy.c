// SPDX-License-Identifier: GPL-2.0-only
#include <linux/types.h>
#include <linux/errno.h>
#include <linux/sched.h>
#include "q10_store_policy.h"
struct q10_store_context q10_store_context;
/* All callers hold NANDX's existing controller mutex. */
int q10_store_begin(unsigned int operation,u64 offset,u64 length)
{ return q10_store_enter(&q10_store_context,current,operation,offset,length); }
void q10_store_end(void) { q10_store_leave(&q10_store_context); }
int q10_store_permitted(unsigned int operation,u64 offset,u64 length)
{ return q10_store_check(&q10_store_context,current,operation,offset,length); }
int q10_nand_command_allowed(int cmd)
{ return q10_store_opcode(&q10_store_context,current,cmd); }
