"""USB trial user-space overlay, applied before cpio creation."""
from pathlib import Path
import json

def apply_usb1(entries, put, out, root):
    for name in ['q10-usb-up','q10-usb-config']:
        put('usr/sbin/'+name, (root/'port/usb1'/name).read_text(), 0o755)
    for name in ['mtu3.ko','dummy_hcd.ko','q10_usb_guard.ko']:
        entries['lib/q10/'+name] = ('file', 0o644, (out/name).read_bytes())
    network = entries['etc/config/network'][2].decode()
    put('etc/config/network', network + "\nconfig interface 'usb'\n option device 'usb0'\n option proto 'static'\n option ipaddr '192.168.77.1'\n option netmask '255.255.255.0'\n option defaultroute '0'\n option peerdns '0'\n")
    dhcp = entries['etc/config/dhcp'][2].decode()
    put('etc/config/dhcp', dhcp + "\nconfig dhcp 'usb'\n option interface 'usb'\n option start '100'\n option limit '50'\n option leasetime '1h'\n list dhcp_option '3'\n list dhcp_option '6'\n")
    firewall = entries['etc/config/firewall'][2].decode()
    put('etc/config/firewall', firewall + "\nconfig zone 'usb_mgmt'\n option name 'usb_mgmt'\n list network 'usb'\n option input 'ACCEPT'\n option output 'ACCEPT'\n option forward 'REJECT'\n")
    system = entries['etc/config/system'][2].decode().replace('Q10-RAM1','Q10-USB1')
    put('etc/config/system', system)
    meta = json.loads(entries['etc/q10-build.json'][2])
    meta.update(stage='openwrt-usb1', usb_management='RNDIS, manual activation; hardware not yet tested',
                usb_ip='192.168.77.1', password='User runs passwd before manual USB binding; RAM session only',
                usb_power='SPM read-only guard before MTU3 load; no PMIC/power-domain writes implemented')
    put('etc/q10-build.json', json.dumps(meta,indent=2)+'\n')
