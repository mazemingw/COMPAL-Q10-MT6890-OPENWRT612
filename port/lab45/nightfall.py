"""Install the theme from Nikolai752/nightfall-openwrt b870d7f, without monitor or extra ACLs."""
from pathlib import Path
from hashlib import sha256
import subprocess,sys,shutil,tarfile
r=Path(sys.argv[1]).resolve()
o=Path('out/lab45').resolve()
archive=o/'theme.tar.gz'
assert sha256(archive.read_bytes()).hexdigest()=='bea424dde792e310b2d465d590970853cec955718464897ef9f830017472850b'
src=r.parent/'nightfall-src'
with tarfile.open(archive) as t:
    for m in t:
        if m.issym():
            assert m.linkname=='nightfall' or m.linkname in ('/etc/nightfall-bg.json','/etc/nightfall-logo.json','/etc/nightfall-prefs.json')
            if m.linkname!='nightfall': continue
        assert m.isfile() or m.isdir() or m.issym()
        assert not m.name.startswith('/') and '..' not in Path(m.name).parts
        t.extract(m,src,filter='data')
nf=src/'luci-theme-nightfall'
subprocess.run(['sh','modules/build.sh'],cwd=nf,check=True)
def edit(file,a,b):
    s=file.read_text()
    assert s.count(a)==1,a
    file.write_text(s.replace(a,b))
lmo=r/'usr/lib/lua/luci/i18n/nightfall.zh-cn.lmo'
subprocess.run([o/'lmo/po2lmo',nf/'po/zh_Hans/nightfall.po',lmo],check=True)
assert sha256(lmo.read_bytes()).hexdigest()=='745fb65d4b92baba895a0b7876a5b311ea7f491fa4e038f70a00084d8c2c2084'
assert '个性化'.encode() in lmo.read_bytes()
lic=r/'usr/share/doc/luci-theme-nightfall'
lic.mkdir(parents=True)
for n in ('LICENSE','NOTICE'):shutil.copyfile(src/n,lic/n)
(lic/'Q10').write_text('Based on https://github.com/Nikolai752/nightfall-openwrt b870d7f. Q10 Lab45 modifications: local preferences, Q10 header and overview, no monitor or update service.\n')
www=r/'www/luci-static'
res=www/'resources'
themes=r/'usr/share/ucode/luci/template/themes'
media=www/'nightfall'
base=nf/'htdocs/luci-static'
for name in ['nightfall','nightfall-dark','nightfall-light']:
    for a,b in [(base,www),(nf/'ucode/template/themes',themes)]:
        if name=='nightfall':shutil.copytree(a/name,b/name)
        else:(b/name).symlink_to('nightfall')
for name in ['menu-nightfall.js','nightfall-qr.js','view/nightfall/login.js']:
    (res/name).parent.mkdir(exist_ok=True)
    shutil.copyfile(base/'resources'/name,res/name)
cfg=r/'etc/config/luci'
marker="config internal 'themes'\n"
edit(cfg,marker,marker+"""	option Nightfall '/luci-static/nightfall'
	option NightfallDark '/luci-static/nightfall-dark'
	option NightfallLight '/luci-static/nightfall-light'
""")
assert "option mediaurlbase '/luci-static/design'" in cfg.read_text()
templates=themes/'nightfall'
edit(templates/'footer.ut',"L.require('nightfall-overview'); L.require('nightfall-netbar')","L.require('q10-phone-header')")
anchor='<div id="maincontent" class="container">'
edit(templates/'header.ut',anchor,anchor+'\n<div id="q10-nf"><span id="q10-nf-anchor" hidden></span></div>')
edit(res/'q10-phone-header.js',"var target=document.getElementById('indicators')","var target=document.getElementById('q10-nf-anchor')||document.getElementById('indicators')")
with (media/'cascade.css').open('a') as f:
    f.write('\n/* Q10 Lab45 */\n#q10-nf{display:flex;justify-content:flex-end;margin:0 0 12px}#q10-nf #q10-phone-header{flex-wrap:wrap;justify-content:flex-end;margin:0;max-width:100%}\n')
js=media/'nightfall.js'
# Retain local preferences, local photo and logo. The separate monitor normally
# provides router sync, overview tiles, configuration backups and updates.
edit(js,'var TABS = [','/* Q10 Lab45 theme only */ var TABS = [')
edit(js,'var tabbar = h(', "TABS=TABS.filter(function(t){return t[0]!=='ov' && t[0]!=='more';});\n\t\tvar tabbar = h(")
for name in ('pushNow(manual)','push()','fetchPhoto()','fetchLogo()','checkUpdate(manual, announce)','updAvail()','pull(force)','routerExec(args)'):
    a='function '+name+' {'
    ret='Promise.reject(new Error("仅在本浏览器保存"))' if name.startswith('routerExec') else 'Promise.resolve()' if name.startswith(('pushNow','pull')) else 'null'
    edit(js,a,a+' return '+ret+';')
edit(js,'prefs.updCheck === false','true /* Q10 offline */')
for p in (media,templates,res/'view/nightfall',lic):
    for f in [p,*p.rglob('*')]:
        if not f.is_symlink():f.chmod(0o755 if f.is_dir() else 0o644)
for f in templates.glob('*.ut'):
    subprocess.run(['qemu-aarch64','-L',r,r/'usr/bin/ucode','-T','-c','-o',src/'test.uc',f],check=True)
shutil.copyfile(js,o/'nightfall.js')
print('LAB45_NIGHTFALL_ZH_CN_OK')
