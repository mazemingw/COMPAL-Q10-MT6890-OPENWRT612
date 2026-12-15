/* SPDX-License-Identifier: GPL-2.0-only */
#include "q10_store_core.h"
extern struct q10_store_context q10_store_context;
int q10_store_begin(unsigned int operation,u64 offset,u64 length);
void q10_store_end(void);
int q10_store_permitted(unsigned int operation,u64 offset,u64 length);
int q10_nand_command_allowed(int cmd);
