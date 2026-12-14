"""Prepare explicit Q10 readback/boot-only files locally. Executes no DA or flash tool."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
STAGE = Path('C:/q10-trial-20261211')
FW = ROOT.parent / 'guanfang-yuanbanbao/BM1R1A.GLO_023.040'
OUT = ROOT / 'out/partition-trial'


def write_xml(root, path):
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def main():
    global STAGE, OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-dir', type=Path, default=STAGE)
    parser.add_argument('--output-dir', type=Path, default=OUT)
    parser.add_argument('--slots', choices=['a', 'ab'], default='ab')
    args = parser.parse_args()
    STAGE, OUT = args.stage_dir.resolve(), args.output_dir.resolve()
    packed = json.loads((OUT / 'packing-verification.json').read_text())
    candidate_name = packed['candidate']
    STAGE.mkdir(exist_ok=True)
    (STAGE / 'readback').mkdir(exist_ok=True)
    (STAGE / 'logs').mkdir(exist_ok=True)
    source_files = {
        'DA_BR.bin': FW / 'download_agent/DA_BR.bin',
        'flash.xsd': FW / 'download_agent/flash.xsd',
        candidate_name: OUT / candidate_name,
        'boot-q10-original-restore.img': OUT / 'boot-q10-original-restore.img',
    }
    hashes = {}
    for name, source in source_files.items():
        shutil.copyfile(source, STAGE / name)
        hashes[name] = hashlib.sha256(source.read_bytes()).hexdigest()
        assert hashlib.sha256((STAGE / name).read_bytes()).hexdigest() == hashes[name]
    assert hashes['DA_BR.bin'] == 'f5e7668a0dc481ca67a974ae29449996c4806965c3c7fdeedeb38cd1a03c295c'
    assert hashes['boot-q10-original-restore.img'] == '612a2a7b0a68ec87967eb2778ba04476eb3e8646751f87cce9843e59cf385440'
    assert hashes[candidate_name] == packed['candidate_sha256']
    template = ET.parse(FW / 'MT6890_openwrt_scatter.xml').getroot()
    parts = template.findall('./storage_type/partition_index')
    assert len(parts) == 47
    for part in parts:
        part.find('is_download').text = 'false'
        part.find('file_name').text = 'NONE'
    write_xml(template, STAGE / 'scatter-readonly.xml')
    for slot in args.slots:
        for mode, image in [('diagnostic', candidate_name), ('restore', 'boot-q10-original-restore.img')]:
            scatter = copy.deepcopy(template)
            selected = [p for p in scatter.findall('./storage_type/partition_index') if p.findtext('partition_name') == 'boot_' + slot]
            assert len(selected) == 1 and int(selected[0].findtext('partition_size'), 16) == 33554432
            selected[0].find('is_download').text = 'true'
            selected[0].find('file_name').text = image
            scatter_name = f'scatter-{mode}-boot-{slot}.xml'
            write_xml(scatter, STAGE / scatter_name)
            flash = ET.parse(FW / 'download_agent/flash.xml').getroot()
            flash.find('dagent').text = str(STAGE / 'DA_BR.bin')
            flash.find('scatter').text = str(STAGE / scatter_name)
            write_xml(flash, STAGE / f'flash-{mode}-boot-{slot}.xml')
    flash = ET.parse(FW / 'download_agent/flash.xml').getroot()
    flash.find('dagent').text = str(STAGE / 'DA_BR.bin')
    flash.find('scatter').text = str(STAGE / 'scatter-readonly.xml')
    write_xml(flash, STAGE / 'flash-readonly.xml')
    config = ET.Element('cflashtool-config', version='2.0')
    general = ET.SubElement(config, 'general')
    connect = ET.SubElement(general, 'connect-args', version='1.0', com_port_name='', baud_rate='921600',
                            timeout_ms='300000', com_port_type='USB-PCIE', conn_stage='2nd DA')
    ET.SubElement(connect, 'flash-xml').text = str(STAGE / 'flash-readonly.xml')
    ET.SubElement(connect, 'auth-file').text = ''
    ET.SubElement(connect, 'cert-file').text = ''
    ET.SubElement(connect, 'da-file').text = str(STAGE / 'DA_BR.bin')
    ET.SubElement(general, 'runtime-parameter', version='1.0', da_log_level='INFO', system_os='WINDOWS',
                  battery_status='1', log_channel='USB', checksum_level='6')
    ET.SubElement(general, 'log-info', version='1.0', log_path=str(STAGE / 'logs'), clean_hours='168')
    commands = ET.SubElement(config, 'commands')
    for name in ['misc', 'boot_a', 'boot_b']:
        command = ET.SubElement(commands, 'READ-PARTITION', version='1.0', partition=name)
        ET.SubElement(command, 'target-file', version='1.0', file_type='LOCAL_FILE', file_name=str(STAGE / 'readback' / (name + '.bin')))
    write_xml(config, STAGE / 'console-readback.xml')
    validation_env = dict(os.environ, Q10_XSD=str((ROOT / 'tools/sptool/SP_Flash_Tool_v6.2124_Win/console_mode.xsd').resolve()),
                          Q10_XML=str(STAGE / 'console-readback.xml'))
    validation = '''$ErrorActionPreference='Stop'
$settings=New-Object System.Xml.XmlReaderSettings
$settings.ValidationType=[System.Xml.ValidationType]::Schema
$null=$settings.Schemas.Add($null,$env:Q10_XSD)
$reader=[System.Xml.XmlReader]::Create($env:Q10_XML,$settings)
try { while($reader.Read()) {} } finally { $reader.Dispose() }
'''
    subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', validation], env=validation_env, check=True)
    assert {c.tag for c in commands} == {'READ-PARTITION'}
    assert not any(p.findtext('is_download') == 'true' for p in ET.parse(STAGE / 'scatter-readonly.xml').findall('./storage_type/partition_index'))
    for p in STAGE.glob('scatter-*.xml'):
        if p.name == 'scatter-readonly.xml':
            continue
        selected = [q.findtext('partition_name') for q in ET.parse(p).findall('./storage_type/partition_index') if q.findtext('is_download') == 'true']
        assert selected == ['boot_' + p.stem[-1]], (p, selected)
    result = {'staging_directory': str(STAGE), 'image_hashes': hashes,
              'readback_schema_valid': True, 'readback_commands': ['READ-PARTITION misc', 'READ-PARTITION boot_a', 'READ-PARTITION boot_b'],
              'readback_scatter_download_entries': 0, 'write_scatters_selected_partitions': 'one boot_a or boot_b only, explicit filename',
              'device_flash_written': False, 'write_configuration_executed': False,
              'ab_auto_fallback_verified': False, 'da_readback_tested': False}
    (OUT / 'bundle-verification.json').write_text(json.dumps(result, indent=2) + '\n')
    (STAGE / 'bundle-verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
