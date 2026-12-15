"""Build an isolated Q10 VBUS comparison module. Does not edit the kernel tree."""
from pathlib import Path
import shutil, subprocess, hashlib, difflib
base=Path('/home/ma/q10-kernel612')
k=base/'build/product2/linux-6.12.118'
src=k/'drivers/usb/mtu3'
out=base/'out/q10-vbus-compare'
out.mkdir(exist_ok=True)
assert hashlib.sha256((src/'mtu3.ko').read_bytes()).hexdigest()=='9e0f46a52c0d4e9e4f5028998f84d98af5408d626823e5adca388e7fa90d636f'
for f in src.iterdir():
 if f.name=='Makefile' or f.suffix in ('.h','.c') and not f.name.endswith('.mod.c'):shutil.copyfile(f,out/f.name)
file=out/'mtu3_core.c'
s=file.read_text()
a=s.index('\t/* If usb3_en==0')
b=s.index('\n\tdev_dbg',a)
new=s[:a]+'''	/* Q10 GLO_023.040 Image 0x763a54: tell the MAC that VBUS is
	 * present before USB3_EN. Never drive a VBUS supply or the host pin.
	 * This test module only runs with an actual attached device cable.
	 */
	struct extcon_dev *edev = mtu->ssusb->otg_switch.edev;
	u32 mask = VBUS_FRC_EN | VBUS_ON;
	bool q10 = of_machine_is_compatible("mediatek,evb6890v1_64_cpe_nand");
	u32 before = mtu3_readl(mtu->mac_base, U3D_MISC_CTRL);

	if (q10 && (!enable || (edev &&
				extcon_get_state(edev, EXTCON_USB) == 1 &&
				extcon_get_state(edev, EXTCON_USB_HOST) == 0))) {
		if (enable)
			mtu3_setbits(mtu->mac_base, U3D_MISC_CTRL, mask);
		else
			mtu3_clrbits(mtu->mac_base, U3D_MISC_CTRL, mask);
	}
	if (enable)
		mtu3_setbits(mtu->mac_base, U3D_USB3_CONFIG, USB3_EN);
	else
		mtu3_clrbits(mtu->mac_base, U3D_USB3_CONFIG, USB3_EN);

	dev_info(mtu->dev, "Q10-SS VBUS misc=%08x->%08x enable=%d\\n",
		 before, mtu3_readl(mtu->mac_base, U3D_MISC_CTRL), enable);
''' + s[b:]
file.write_text(new)
f='drivers/usb/mtu3/mtu3_core.c'
(out/'vbus.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),new.splitlines(True),'a/'+f,'b/'+f)))
subprocess.run(['make','-s','-C',str(k),'ARCH=arm64','CROSS_COMPILE=aarch64-linux-gnu-',f'M={out}','-j4','modules'],check=True)
print(hashlib.sha256((out/'mtu3.ko').read_bytes()).hexdigest())
