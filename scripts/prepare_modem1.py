"""Integrate Q10 MD1 domain and bounded LK handover in an isolated kernel."""
from pathlib import Path
import sys,shutil,re
from prepare_nand_readonly import replace_once
def body_span(text,name):
    pattern=r'^(?:static\s+)?(?:int|void)\s+(?:__init\s+)?'+re.escape(name)+r'\s*\([^;{}]*\)\s*\{'
    matches=list(re.finditer(pattern,text,re.M))
    assert len(matches)==1,(name,len(matches))
    start=matches[0].end();depth=1
    tokens=re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]',re.S)
    for token in tokens.finditer(text,start):
        if token[0]=='{':depth+=1
        elif token[0]=='}':
            depth-=1
            if not depth:return start,token.start()
    raise ValueError('Unterminated function: '+name)
ROOT=Path(__file__).resolve().parents[1]
kernel,out=map(Path,sys.argv[1:3])
directory=kernel/'drivers/pmdomain/mediatek'
table=directory/'mt6890-q10-pcie-pm.h';s=table.read_text()
if 'Q10_SCPD_MD' not in s:
    s=replace_once(s,'static const struct scpsys_domain_data q10_pcie_domains[] = {',
'''#define Q10_SCPD_MD BIT(14)
#if Q10_SCPD_MD > 0xffff
#error Q10_MD_domain_capability_does_not_fit_u16
#endif
static const struct scpsys_domain_data q10_pcie_domains[] = {
	[7] = {
		.name = "q10-md1", .sta_mask = BIT(0), .ctl_offs = 0x300,
		.pwr_sta_offs = 0x16c, .pwr_sta2nd_offs = 0x170,
		.caps = Q10_SCPD_MD | MTK_SCPD_KEEP_DEFAULT_OFF | MTK_SCPD_ACTIVE_WAKEUP,
	},''');table.write_text(s)
shutil.copyfile(ROOT/'port/modem1/q10-md-power.h',directory/'q10-md-power.h')
p=directory/'mtk-pm-domains.c';s=p.read_text()
anchor='static int scpsys_power_on(struct generic_pm_domain *genpd)'
if 'q10-md-power.h' not in s:
    s=replace_once(s,anchor,'#include "q10-md-power.h"\n\n'+anchor)
    for name,target in [('scpsys_power_on','q10_md_power_on'),('scpsys_power_off','q10_md_power_off')]:
        a,b=body_span(s,name);part=s[a:b]
        part=replace_once(part,'\tint ret;\n','\tint ret;\n\n\tif (MTK_SCPD_CAPS(pd, Q10_SCPD_MD))\n\t\treturn '+target+'(pd);\n')
        s=s[:a]+part+s[b:]
    p.write_text(s)
# Bound the vendor's tag walker before accepting any LK-provided offsets.
p=kernel/'drivers/misc/mediatek/ccci_util/ccci_util_lib_fo.c';s=p.read_text()
a,b=body_span(s,'find_ccci_tag_inf')
s=s[:a]+'''
	unsigned int i, cursor = 0, offset, bytes, next, namesize, header_size;
	int copy_size;
	char tag_name[CCCI_TAG_NAME_LEN_V2 + 1];
	union { struct _ccci_tag v1; struct _ccci_tag_v2 v2; } tag;
	if (!buf || !name || !s_g_lk_inf_base) return -EINVAL;
	if (!s_g_tag_inf_size || s_g_tag_inf_size > MAX_LK_INFO_SIZE ||
	    s_g_tag_cnt > s_g_tag_inf_size / sizeof(struct _ccci_tag)) return -EBADMSG;
	header_size = s_g_lk_info_tag_version >= CCCI_LK_INFO_VER_V2 ? sizeof(tag.v2) : sizeof(tag.v1);
	for (i = 0; i < s_g_tag_cnt; i++) {
		if (cursor > s_g_tag_inf_size || header_size > s_g_tag_inf_size - cursor) return -EBADMSG;
		memset(&tag, 0, sizeof(tag));
		memcpy_fromio(&tag, s_g_lk_inf_base + cursor, header_size);
		if (s_g_lk_info_tag_version >= CCCI_LK_INFO_VER_V2) {
			namesize = sizeof(tag.v2.tag_name);
			memcpy(tag_name, tag.v2.tag_name, namesize);
			offset = tag.v2.data_offset; bytes = tag.v2.data_size; next = tag.v2.next_tag_offset;
		} else {
			namesize = sizeof(tag.v1.tag_name);
			memcpy(tag_name, tag.v1.tag_name, namesize);
			offset = tag.v1.data_offset; bytes = tag.v1.data_size; next = tag.v1.next_tag_offset;
		}
		tag_name[namesize] = 0;
		if (offset > s_g_tag_inf_size || bytes > s_g_tag_inf_size - offset) return -EBADMSG;
		if (!strcmp(tag_name, name)) {
			copy_size = min(size, bytes);
			memcpy_fromio(buf, s_g_lk_inf_base + offset, copy_size);
			return copy_size;
		}
		cursor = next;
	}
	return -ENOENT;
'''+s[b:]
a,b=body_span(s,'collect_lk_boot_arguments');part=s[a:b]
part=replace_once(part,'\tint ret;','\tint ret, property_len;')
part=replace_once(part,'"ccci,modem_info_v2",\n\t\t\tNULL);','"ccci,modem_info_v2",\n\t\t\t&property_len);')
part=replace_once(part,'if (lk_info_parsing_v2(raw_ptr) == 1) /* No md enabled in LK */\n\t\t\treturn 0;',
'''if (property_len < sizeof(struct _ccci_lk_info_v2)) return -EINVAL;
		ret = lk_info_parsing_v2(raw_ptr);
		if (ret) return ret == 1 ? 0 : ret;''')
part=replace_once(part,'"ccci,modem_info",\n\t\t\tNULL);','"ccci,modem_info",\n\t\t\t&property_len);')
part=replace_once(part,'\t\tlk_info_parsing_v1(raw_ptr);','\t\tif (property_len < sizeof(struct _ccci_lk_info)) return -EINVAL;\n\t\tlk_info_parsing_v1(raw_ptr);')
s=s[:a]+part+s[b:]
for name,statement in [('lk_info_parsing_v1','return;'),('lk_info_parsing_v2','return -EINVAL;')]:
    a,b=body_span(s,name);part=s[a:b]
    marker='\ts_g_lk_inf_base = ccci_map_phy_addr('
    condition='''\tif (!lk_inf.lk_info_size || lk_inf.lk_info_tag_num <= 0 ||
	    lk_inf.lk_info_tag_num > lk_inf.lk_info_size / sizeof(struct _ccci_tag) ||
	    lk_inf.lk_info_base_addr < 0x40000000ULL ||
	    lk_inf.lk_info_base_addr > 0x80000000ULL - MAX_LK_INFO_SIZE) { '''+statement+' }\n'
    part=replace_once(part,marker,condition+marker);s=s[:a]+part+s[b:]
p.write_text(s)
p=kernel/'drivers/misc/mediatek/eccci/mt6890/md_sys1_platform.c';s=p.read_text()
s=replace_once(s,'retval = pm_runtime_get_sync(&dev_ptr->dev);','retval = pm_runtime_resume_and_get(&dev_ptr->dev);\n\tif (retval < 0) return retval;')
s=replace_once(s,'\t\tpm_runtime_get_sync(&md->plat_dev->dev);','\t\tret = pm_runtime_resume_and_get(&md->plat_dev->dev);\n\t\tif (ret < 0) return ret;')
s=replace_once(s,'\t\tpm_runtime_put_sync(&md->plat_dev->dev);','\t\tret = pm_runtime_put_sync(&md->plat_dev->dev);\n\t\tif (ret < 0) return ret;')
p.write_text(s)
print('Prepared Q10 MD1 domain, checked runtime PM and bounded LK tags')
