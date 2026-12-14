"""Add an explicit USB2 recovery parameter to the unchanged MTU3 module ABI."""
from pathlib import Path
R=Path(__file__).resolve().parents[1];p=R/'build/product2/linux-6.12.118/drivers/usb/mtu3/mtu3_plat.c'
s=p.read_text()
if 'q10_usb2' not in s:
 s=s.replace('/* u2-port0 should be powered on and enabled; */','''static bool q10_usb2;
module_param(q10_usb2, bool, 0444);
MODULE_PARM_DESC(q10_usb2, "Q10 recovery: use only USB2 PHY and disable SS port");

/* u2-port0 should be powered on and enabled; */''')
 needle='\tif (ssusb->num_phys > 0) {';assert needle in s
 s=s.replace(needle,'\tif (q10_usb2 && ssusb->num_phys > 1)\n\t\tssusb->num_phys = 1;\n'+needle,1)
 needle='\tof_property_read_u32(node, "mediatek,u3p-dis-msk", &ssusb->u3p_dis_msk);';assert needle in s
 s=s.replace(needle,needle+'\n\tif (q10_usb2) {\n\t\tssusb->u3p_dis_msk |= BIT(0);\n\t\tdev_warn(dev, "Q10 forced USB2 recovery mode\\n");\n\t}')
 p.write_text(s)
print('Q10_USB2_RECOVERY_PARAMETER_READY')
