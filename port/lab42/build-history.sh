#!/bin/bash
set -euo pipefail
src=$PWD/port/lab42
cd "out/lab42${suffix:-}"
if [ ! -s sqlite.zip ];then
 curl --max-time 120 --retry 2 -fsSL https://www.sqlite.org/2026/sqlite-amalgamation-3550000.zip -o sqlite.zip.part
 mv sqlite.zip.part sqlite.zip
fi
python3 - <<'PY'
import hashlib,zipfile
assert hashlib.sha3_256(open('sqlite.zip','rb').read()).hexdigest()=='d1ae05ff834bde94ce8d795034d3727ea12fae09711b96703539ba580b824214'
with zipfile.ZipFile('sqlite.zip') as z:
 for n in ['sqlite3.c','sqlite3.h']:open(n,'wb').write(z.read('sqlite-amalgamation-3550000/'+n))
PY
if [ ! -f sqlite3.o ] || [ sqlite.zip -nt sqlite3.o ];then
 aarch64-linux-gnu-gcc -Os -DSQLITE_THREADSAFE=0 -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_TEMP_STORE=3 -c sqlite3.c -o sqlite3.o
fi
aarch64-linux-gnu-gcc -Wall -Werror -Os -I. -static -s "$src/history.c" sqlite3.o -lm -o q10-history
