"""Apply to a private copy of Lab9 MTU3 (SS VBUS and disconnect fixes)."""
from pathlib import Path
def edit(name,a,b):
 p=Path(name)
 s=p.read_text()
 assert s.count(a)==1,(p,a)
 p.write_text(s.replace(a,b))
# Keep the raw VBUS/ID observations for the SS lane workaround, but only
# the power driver will request role changes. No autonomous extcon switching.
edit('mtu3_plat.c','if (otg_sx->role_sw_used || otg_sx->manual_drd_enabled)','if (otg_sx->manual_drd_enabled)')
edit('mtu3_dr.c','static void switch_port_to_host','static int switch_port_to_host')
edit('mtu3_dr.c','static void switch_port_to_device','static int switch_port_to_device')
edit('mtu3_dr.c','ssusb_check_clocks(ssusb, check_clk);\n\n\t/* after', 'if (ssusb_check_clocks(ssusb, check_clk))\n\t\treturn -ETIMEDOUT;\n\n\t/* after')
edit('mtu3_dr.c','toggle_opstate(ssusb);','toggle_opstate(ssusb);\n\treturn 0;')
edit('mtu3_dr.c','\tssusb_check_clocks(ssusb, check_clk);\n}', '\treturn ssusb_check_clocks(ssusb, check_clk);\n}')
# Called under role_switch->lock. No class/port callbacks from the IRQ.
p=Path('mtu3_dr.c')
s=p.read_text()
a=s.index('static int ssusb_role_sw_set(')
b=s.index('static int ssusb_role_sw_register(',a)
s=s[:a]+r"""
/* The switch core serializes .set and .get. NONE is a physical stop with
 * the port disconnected. Preserve gadget binding and the pullup request. */
static int q10_none(struct ssusb_mtk *ssusb)
{
	struct mtu3 *mtu = ssusb->u3d;
	void __iomem *ippc = ssusb->ippc_base;
	unsigned long flags;
	u32 mask = SSUSB_U2_PORT_DIS | SSUSB_U2_PORT_PDN;
	int ret;

	if (ssusb->is_host) {
		ret = ssusb_set_vbus(&ssusb->otg_switch, 0);
		if (ret)
			return ret;
		ssusb_set_force_mode(ssusb, MTU3_DR_FORCE_DEVICE);
		mtu3_clrbits(ippc, U3D_SSUSB_IP_PW_CTRL2, SSUSB_IP_DEV_PDN);
		ret = switch_port_to_device(ssusb);
		if (ret)
			return ret;
		ssusb->is_host = false;
		spin_lock_irqsave(&mtu->lock, flags);
		mtu3_clrbits(mtu->mac_base, U3D_DEVICE_CONTROL, DC_SESSION);
		mtu3_clrbits(mtu->mac_base, U3D_POWER_MANAGEMENT, SOFT_CONN);
		mtu3_clrbits(mtu->mac_base, U3D_MISC_CTRL, VBUS_FRC_EN | VBUS_ON);
		spin_unlock_irqrestore(&mtu->lock, flags);
	}
	spin_lock_irqsave(&mtu->lock, flags);
	if (mtu->is_active) {
		if (mtu->g.speed != USB_SPEED_UNKNOWN) {
			mtu3_gadget_disconnect(mtu);
			mtu->g.speed = USB_SPEED_UNKNOWN;
		}
		mtu3_stop(mtu);
	}
	spin_unlock_irqrestore(&mtu->lock, flags);
	synchronize_irq(mtu->irq);
	mtu3_setbits(ippc, SSUSB_U2_CTRL(0), mask);
	if (ssusb->otg_switch.is_u3_drd)
		mtu3_setbits(ippc, SSUSB_U3_CTRL(0), SSUSB_U3_PORT_DIS | SSUSB_U3_PORT_PDN);
	mtu3_setbits(ippc, U3D_SSUSB_IP_PW_CTRL2, SSUSB_IP_DEV_PDN);
	return (mtu3_readl(ippc, SSUSB_U2_CTRL(0)) & mask) == mask ? 0 : -EIO;
}

static int ssusb_role_sw_set(struct usb_role_switch *sw, enum usb_role role)
{
	struct ssusb_mtk *ssusb = usb_role_switch_get_drvdata(sw);
	struct mtu3 *mtu = ssusb->u3d;
	unsigned long flags;
	int ret = pm_runtime_resume_and_get(ssusb->dev);
	if (ret < 0)
		return ret;
	ret = q10_none(ssusb);
	if (ret || role == USB_ROLE_NONE)
		goto out;
	mtu3_clrbits(ssusb->ippc_base, U3D_SSUSB_IP_PW_CTRL2, SSUSB_IP_DEV_PDN);
	if (role == USB_ROLE_HOST) {
		ssusb_set_force_mode(ssusb, MTU3_DR_FORCE_HOST);
		ssusb->is_host = true;
		ret = switch_port_to_host(ssusb);
	} else if (role == USB_ROLE_DEVICE) {
		ssusb_set_force_mode(ssusb, MTU3_DR_FORCE_DEVICE);
		ret = switch_port_to_device(ssusb);
		if (!ret) {
			spin_lock_irqsave(&mtu->lock, flags);
			mtu3_start(mtu);
			spin_unlock_irqrestore(&mtu->lock, flags);
		}
	} else {
		ret = -EINVAL;
	}
	if (ret)
		q10_none(ssusb);
out:
	dev_info(ssusb->dev, "Lab24 role %d completed rc=%d\n", role, ret);
	pm_runtime_put(ssusb->dev);
	return ret;
}

static enum usb_role ssusb_role_sw_get(struct usb_role_switch *sw)
{
	struct ssusb_mtk *ssusb = usb_role_switch_get_drvdata(sw);
	return ssusb->is_host ? USB_ROLE_HOST :
		ssusb->u3d->is_active ? USB_ROLE_DEVICE : USB_ROLE_NONE;
}

"""+s[b:]
p.write_text(s)
edit('mtu3_dr.c','role_sx_desc.allow_userspace_control = true;', 'role_sx_desc.allow_userspace_control = false;')
edit('mtu3_dr.c','ssusb_set_mode(otg_sx, otg_sx->default_role);', '''if (usb_role_switch_set_role(otg_sx->role_sw, USB_ROLE_NONE)) {
		usb_role_switch_unregister(otg_sx->role_sw);
		return -EIO;
	}''')

edit("mtu3_dr.c","if (!vbus)","if (!vbus || otg_sx->role_sw_used)")

# Register only after the pinctrl, PMIF, charger and TPHY drivers.
edit('mtu3_plat.c','static bool q10_usb2;',r'''#include "../../q10/usb-board.h"
static bool q10_controller_ready;
static bool q10_mux_ready;
bool q10_mtu3_ready(void)
{
 return smp_load_acquire(&q10_controller_ready);
}
static bool q10_usb2;''')
edit('mtu3_plat.c','/* all elements are set to ZERO as default value */',r'''/* Do not touch the controller unless both power domains are live. */
	ret = q10_usb_guard_init();
	if (ret)
		return dev_err_probe(dev, ret, "Q10 SSUSB power guard\n");
	ret = q10_vusb_init();
	if (ret == -EPROBE_DEFER)
		return dev_err_probe(dev, ret, "Q10 PMIF pending\n");
	if (ret) {
		dev_warn(dev, "Q10 VUSB unavailable %d, USB2 only\n", ret);
		q10_usb2 = true;
	}
	if (!q10_mux_ready && !q10_usb2) {
		ret = q10_switch_init();
		if (ret) {
			dev_warn(dev, "Q10 SS lane mux unavailable %d, USB2 only\n", ret);
			q10_usb2 = true;
		} else {
			q10_mux_ready = true;
		}
	}
	/* all elements are set to ZERO as default value */''')
edit('mtu3_plat.c','pm_runtime_forbid(dev);',r'''pm_runtime_forbid(dev);
	dev_info(dev, "Lab24 built-in MTU3 ready, USB2-only=%d\n", q10_usb2);
	smp_store_release(&q10_controller_ready, true);''')
edit('mtu3_plat.c','.name = MTU3_DRIVER_NAME,','.name = MTU3_DRIVER_NAME,\n\t\t.suppress_bind_attrs = true,')
edit('mtu3_plat.c','module_platform_driver(mtu3_driver);','''static int __init q10_mtu3_init(void)
{
 return platform_driver_register(&mtu3_driver);
}
late_initcall(q10_mtu3_init);''')

# Do not reset xHCI while q10_none has powered down both U2/U3 ports.
# The sole xHCI child is created on the first confirmed host transition.
edit('mtu3_dr.h','int ssusb_host_init(struct ssusb_mtk *ssusb, struct device_node *parent_dn);',
     'int q10_attach_xhci(struct ssusb_mtk *ssusb);\nint ssusb_host_init(struct ssusb_mtk *ssusb, struct device_node *parent_dn);')
p=Path('mtu3_host.c')
x=p.read_text()
a=x.index('\tstruct device *parent_dev = ssusb->dev;',x.index('int ssusb_host_init('))
b=x.index('void ssusb_host_exit(',a)
p.write_text(x[:a]+r'''	ssusb_host_setup(ssusb);
	if (ssusb->dr_mode == USB_DR_MODE_OTG)
		return 0;
	return q10_attach_xhci(ssusb);
}

int q10_attach_xhci(struct ssusb_mtk *ssusb)
{
	struct device *dev = ssusb->dev;
	struct device_node *child;
	struct platform_device *pdev;
	int ret;

	child = of_get_child_by_name(dev->of_node, "xhci0");
	if (!child)
		return -ENODEV;
	pdev = of_find_device_by_node(child);
	if (!pdev) {
		ret = of_platform_populate(dev->of_node, NULL, NULL, dev);
		if (ret)
			goto out;
		pdev = of_find_device_by_node(child);
	}
	ret = pdev && device_is_bound(&pdev->dev) ? 0 : -ENODEV;
	if (pdev)
		put_device(&pdev->dev);
out:
	of_node_put(child);
	if (ret)
		of_platform_depopulate(dev);
	dev_info(dev, "Lab24 xHCI host bind rc=%d\n", ret);
	return ret;
}

'''+x[b:])
edit('mtu3_dr.c','ret = switch_port_to_host(ssusb);','ret = switch_port_to_host(ssusb);\n\t\tif (!ret)\n\t\t\tret = q10_attach_xhci(ssusb);')
edit('mtu3_host.c','#include <linux/of_platform.h>','#include <linux/of_platform.h>\n#include <linux/platform_device.h>')
