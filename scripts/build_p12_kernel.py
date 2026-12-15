from pathlib import Path
import shutil, difflib, re, subprocess, hashlib
r=Path('/home/ma/q10-kernel612')
dst=r/'out/p12'
dst.mkdir(exist_ok=True)
src=r/'build/product2/linux-6.12.118'
k=r/'build/p12-linux-6.12.118'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src/'arch/arm64/boot/Image')=='8664f818d1cd2e2d28197a98a5c3b04b5048742e41b07d0d41ca3f37d58086a2'
if not k.exists():subprocess.run(['cp','-a','--reflink=auto',src,k],check=True)
diff=''
for name in ['rndis.h','rndis.c','f_rndis.c']:
 f='drivers/usb/gadget/function/'+name
 s=(src/f).read_text()
 if name=='rndis.h':
  t=re.sub(r'(\tu32\s+speed;)',r'\1\n\tu32\t\t\tusb_link_speed; /* configured USB link, 100 bps units */',s,count=1)
 elif name=='rndis.c':
  start=s.index('\t\tif (params->media_state ==',s.index('case RNDIS_OID_GEN_LINK_SPEED:'))
  end=s.index('\t\tretval =',start)
  t=s[:start]+'''		/* The host can query link capacity before netif_running().
		 * OID_GEN_MEDIA_CONNECT_STATUS still reports the real state.
		 */
		*outbuf = cpu_to_le32(READ_ONCE(params->usb_link_speed) ?:
				      READ_ONCE(params->speed));
		pr_info_ratelimited("Q10 RNDIS speed=%u x100 bps media=%u\\n",
				    le32_to_cpu(*outbuf), params->media_state);
'''+s[end:]
 else:
  pos=s.index('\t\trndis_set_param_dev(rndis->params, net,')
  t=s[:pos]+'''		/* Refresh this on every configuration, including USB 2 fallback. */
		WRITE_ONCE(rndis->params->usb_link_speed,
			   gether_bitrate(cdev->gadget) / 100);
'''+s[pos:]
  pos=t.index('\trndis_uninit(rndis->params);',t.index('static void rndis_disable('))
  t=t[:pos]+'\tWRITE_ONCE(rndis->params->usb_link_speed, 0);\n'+t[pos:]
 assert s!=t
 (k/f).write_text(t)
 diff+=''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),'a/'+f,'b/'+f))
(dst/'rndis.patch').write_text(diff)
enabled=['USB_RTL8152','REALTEK_PHY','USB_NET_DM9601','USB_CONFIGFS_NCM','NF_CONNTRACK_PROCFS']
subprocess.run([k/'scripts/config','--file',k/'.config',*[a for sym in enabled for a in ('-e',sym)]],check=True)
subprocess.run(['make','-s','-C',k,'ARCH=arm64','CROSS_COMPILE=aarch64-linux-gnu-','olddefconfig'],check=True)
for key in enabled:assert 'CONFIG_'+key+'=y' in (k/'.config').read_text()
with (dst/'make.log').open('w') as log:
 subprocess.run(['make','-C',k,'ARCH=arm64','CROSS_COMPILE=aarch64-linux-gnu-','-j8','Image'],stdout=log,stderr=subprocess.STDOUT,check=True)
for p in ['.config','include/generated/utsrelease.h']:
 def cfg(path):return [line for line in path.read_text().splitlines() if not line.startswith('CONFIG_CC_VERSION_TEXT=') and not any(re.match(r'^(# )?CONFIG_'+sym+r'[ =]',line) for sym in enabled+['USB_F_NCM'])]
 assert cfg(src/p)==cfg(k/p),p
shutil.copyfile(k/'arch/arm64/boot/Image',dst/'Image')
shutil.copyfile(k/'.config',dst/'config')
print(sha(dst/'Image'))
assert b'Q10 RNDIS speed=' in (dst/'Image').read_bytes()

