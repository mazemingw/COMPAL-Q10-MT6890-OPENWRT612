/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef Q10_USB_BOARD_H
#define Q10_USB_BOARD_H
int q10_usb_guard_init(void);
int q10_vusb_init(void);
int q10_switch_init(void);
bool q10_mtu3_ready(void);
#endif
