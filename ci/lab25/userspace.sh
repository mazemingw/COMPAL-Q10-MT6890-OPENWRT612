#!/usr/bin/env bash
# Build stand-alone Q10 helpers, without installing or running them.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p out
dest=$(mktemp -d "$PWD/out/helpers-lab25.XXXXXXXX")
cc=(aarch64-linux-gnu-gcc -Os -static -s -Wall)
"${cc[@]}" port/product13/factory.c -o "$dest/q10-factory-ro"
"${cc[@]}" port/product16/voice.c -o "$dest/q10-voice"
"${cc[@]}" port/termfix/q10-pty.c -lutil -o "$dest/q10-pty"
"${cc[@]}" port/store1/q10-ubi.c -o "$dest/q10-ubi"
export GOOS=linux GOARCH=arm64 CGO_ENABLED=0
go build -trimpath -ldflags='-s -w' -o "$dest/q10-transfer" port/product14/transfer.go

if [[ -n ${Q10_PUBLIC_KEY_HEX:-} ]]; then
    [[ $Q10_PUBLIC_KEY_HEX =~ ^[a-fA-F0-9]{64}$ ]] || { echo 'Expected a 32-byte Ed25519 public key in hex' >&2; exit 1; }
    go build -trimpath -ldflags="-s -w -X main.pub=$Q10_PUBLIC_KEY_HEX" \
        -o "$dest/q10-image" port/product20/upgrade.go
fi
if [[ -n ${SQLITE_SRC:-} ]]; then
    "${cc[@]}" -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_THREADSAFE=0 -DSQLITE_OMIT_DEPRECATED \
        -c "$SQLITE_SRC/sqlite3.c" -o "$dest/sqlite3.o"
    "${cc[@]}" -I"$SQLITE_SRC" port/product20/identity.c "$dest/sqlite3.o" -lm -o "$dest/q10-identity"
    "${cc[@]}" -I"$SQLITE_SRC" port/product12/history.c "$dest/sqlite3.o" -lm -o "$dest/q10-history"
fi
(cd "$dest" && sha256sum q10-* >SHA256SUMS && sha256sum -c SHA256SUMS)
echo "User space helpers: $dest"
