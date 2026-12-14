/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q10_READONLY_H
#define Q10_READONLY_H

/* Parallel ONFI only. Program/erase opcodes never reach the NFI register. */
static inline int q10_nand_command_allowed(int command)
{
    switch (command) {
    case 0x00: case 0x05: case 0x30: case 0x31: case 0x32: case 0x3f:
    case 0x70: case 0x78: case 0x90: case 0xe0: case 0xec:
    case 0xee: case 0xef: case 0xff:
        return 1;
    default:
        return 0;
    }
}
#endif
