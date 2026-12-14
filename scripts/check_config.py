"""Verify the final, ordered merge of requested config fragments."""
from pathlib import Path
import sys


def parse(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        if line.startswith('CONFIG_'):
            out[line.partition('=')[0]] = line
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):
            out[line.split()[1]] = line
    return out


actual = parse(sys.argv[1])
expected = {}
for path in sys.argv[2:]:
    expected.update(parse(path))
bad = [f'{line} => {actual.get(key, "absent")}' for key, line in expected.items() if actual.get(key) != line]
if bad:
    raise SystemExit('Config mismatches:\n' + '\n'.join(bad))
print(f'All {len(expected)} requested config settings verified')
