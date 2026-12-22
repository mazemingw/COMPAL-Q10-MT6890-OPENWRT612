from pathlib import Path
import sys
k=Path(sys.argv[1])
def once(path,old,new):
 p=k/path
 text=p.read_text()
 if new in text:return
 assert text.count(old)==1,(path,old)
 p.write_text(text.replace(old,new))
once('net/bridge/br_device.c','#include "br_private.h"','#include "br_private.h"\n#include <linux/device.h>')
once('net/bridge/br_device.c',' if (!strcmp(p->dev->name, "usb0")) return 1;',""" if (!strcmp(p->dev->name, "usb0")) return 1;
 /* Only USB Ethernet devices enslaved to this bridge. Resolve the
  * actual driver, not an ethN name which can belong to another port. */
 if (p->dev->dev.parent && p->dev->dev.parent->bus && !strcmp(p->dev->dev.parent->bus->name, "usb")) {
  const struct device_driver *driver = READ_ONCE(p->dev->dev.parent->driver);
  if (driver && !strcmp(driver->name, "r8152")) return 3;
 }""")
once('drivers/net/q10ppe/Makefile','-DCONFIG_EDMA_RX','-DCONFIG_EDMA_RX -DCONFIG_RA_HW_NAT_IPV6')
once('drivers/net/q10ppe/hnat_common.c',"""			ppe_flow_set |=
			    (BIT_IPV4_DSL_EN | BIT_IPV6_6RD_EN | BIT_IPV6_3T_ROUTE_EN |
			     BIT_IPV6_5T_ROUTE_EN);
			/* ppe_flow_set |= (BIT_IPV6_HASH_FLAB); // flow label */
			ppe_flow_set |= (BIT_IPV6_HASH_GREK);
			ppe_flow_set |= (BIT_IPV4_464XLAT_EN);""","""			/* Native routed IPv6 with TCP/UDP ports only. */
			ppe_flow_set |= BIT_IPV6_5T_ROUTE_EN;""")
