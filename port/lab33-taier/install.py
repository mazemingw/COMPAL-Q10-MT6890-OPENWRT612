"""Install into a staged Q10 rootfs. No changes to the released Lab33 images."""
from pathlib import Path
import sys, json, shutil
here=Path(__file__).resolve().parent
def render(root,meter):
    def put(path,data,mode=0o644):
        p=root/path
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data);p.chmod(mode)
    def js(path,items):
        s=(root/path).read_text(encoding='utf8')
        for old,new in items:
            assert old in s,old
            s=s.replace(old,new)
        put(path,s.encode())
    pref='usr/share/luci/menu.d/luci-app-q10'
    parent='admin/modem'
    routes=['admin/status/q10']+['admin/services/q10-'+n for n in ('apn','bands','sms','dial','at','imei')]
    for suffix in ('.json','-imei.json'):
        path=pref+suffix
        data=json.loads((root/path).read_bytes())
        if suffix=='.json':
            data[parent]=dict(title='5G模组',order=15,action=dict(type='firstchild',preferred='q10',recurse=True))
        for i,old in enumerate(routes):
            if old not in data:continue
            node=data[old]
            assert node['action']['type']=='view' and node['depends']['acl']
            new=parent+'/'+old.split('/')[-1]
            data[new]=dict(node,order=(i+1)*10)
            data[old]=dict(action=dict(type='alias',path=new),depends=node['depends'],firstchild_ineligible=True)
        put(path,json.dumps(data,ensure_ascii=False,indent=2).encode())
    www='www/luci-static/resources/'
    css=json.dumps((here/'signal.css').read_text('utf8'),ensure_ascii=False)
    js(www+'q10-phone-header.js',[
        ("return baseclass.extend({});","document.head.appendChild(E('style',{},["+css+"]));\nreturn baseclass.extend({});"),
        ('admin/status/q10','admin/modem/q10'),
        ('admin/services/q10-sms','admin/modem/q10-sms'),
        ('admin/services/q10-dial','admin/modem/q10-dial'),
        ("const key='q10-incoming-alert'", "const dialPage=()=>[dial,L.url('admin/services/q10-dial')].includes(location.pathname.replace(/\\/$/,''));\n const key='q10-incoming-alert'"),
        ("location.pathname.replace(/\\/$/,'')===dial","dialPage()"),
        ("location.pathname.replace(/\\/$/,'')!==dial","!dialPage()")])
    js(www+'view/q10/overview.js',[("'admin','services','q10-"+s+"'","'admin','modem','q10-"+s+"'") for s in ('apn','at')])
    put(www+'view/q10/taier.js',(here/'taier.js').read_bytes())
    put('usr/libexec/q10-taier',(here/'q10-taier').read_bytes(),0o755)
    put('usr/libexec/q10-taier-meter',meter.read_bytes(),0o755)
    if (root/'usr/sbin/q10-ports').exists():
        fix=here.parent/'lab33-ports-fix'
        put('usr/sbin/q10-ports',(fix/'q10-ports').read_bytes(),0o755)
        put(www+'view/status/include/29_ports.js',(fix/'29_ports.js').read_bytes())
if __name__=='__main__':render(Path(sys.argv[1]),Path(sys.argv[2]))
