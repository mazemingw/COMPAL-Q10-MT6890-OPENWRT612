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
	dev_info(ssusb->dev, "Lab29 role %d completed rc=%d\n", role, ret);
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
	dev_info(dev, "Lab29 built-in MTU3 ready, USB2-only=%d\n", q10_usb2);
	smp_store_release(&q10_controller_ready, true);''')
edit('mtu3_plat.c','.name = MTU3_DRIVER_NAME,','.name = MTU3_DRIVER_NAME,\n\t\t.suppress_bind_attrs = true,')
edit('mtu3_plat.c','module_platform_driver(mtu3_driver);','''static int __init q10_mtu3_init(void)
{
 return platform_driver_register(&mtu3_driver);
}
late_initcall(q10_mtu3_init);''')


# Probe xHCI synchronously while host clocks are enabled at MTU3 probe.
# Do not create/remove platform devices under either role or power locks.
edit('mtu3_host.c','#include <linux/of_platform.h>','#include <linux/of_platform.h>\n#include <linux/platform_device.h>')
edit('mtu3_host.c','check_clk = SSUSB_U3_MAC_RST_B_STS;', 'check_clk |= SSUSB_U3_MAC_RST_B_STS;')
edit('mtu3_host.c','static void ssusb_host_setup(struct ssusb_mtk *ssusb)','static int ssusb_host_setup(struct ssusb_mtk *ssusb)')
edit('mtu3_host.c','\tssusb_host_enable(ssusb);','\tif (ssusb_host_enable(ssusb))\n\t\treturn -ETIMEDOUT;')
edit('mtu3_host.c','\tssusb_set_vbus(&ssusb->otg_switch, 1);','\treturn ssusb_set_vbus(&ssusb->otg_switch, 1);')
edit('mtu3_host.c','\tssusb_host_setup(ssusb);',r'''	ret = ssusb_host_setup(ssusb);
	if (ret) {
		dev_warn(parent_dev, "Lab29 host clocks unavailable rc=%d\n", ret);
		return ssusb->dr_mode == USB_DR_MODE_OTG ? 0 : ret;
	}''')
edit('mtu3_host.c','\tdev_info(parent_dev, "xHCI platform device register success...\\n");',r'''	{
		struct device_node *child = of_get_child_by_name(parent_dn, "xhci0");
		struct platform_device *pdev = child ? of_find_device_by_node(child) : NULL;

		ssusb->q10_host_ready = pdev && device_is_bound(&pdev->dev);
		if (pdev)
			put_device(&pdev->dev);
		of_node_put(child);
		dev_info(parent_dev, "Lab29 xHCI boot bound=%d\n", ssusb->q10_host_ready);
	}''')
edit('mtu3.h','bool is_host;', 'bool is_host;\n\tbool q10_host_ready;')
edit('mtu3_dr.c','\tret = q10_none(ssusb);',r'''	if (role == USB_ROLE_HOST && !ssusb->q10_host_ready) {
		ret = -ENODEV;
		goto out;
	}
	ret = q10_none(ssusb);''')
assert 'of_platform_populate' not in Path('mtu3_dr.c').read_text()
