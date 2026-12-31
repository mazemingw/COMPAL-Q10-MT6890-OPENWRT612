$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
$env:GOARCH='arm64'
$env:GOOS='linux'
$env:CGO_ENABLED='0'
$pub='9935282ff3a99d658a5a3737ad5b8f31d3adfaa9f5fe32ea2758640ce09dded3'
& ./private/diag-lab45/tools/go/bin/go.exe build -trimpath -ldflags "-s -w -X main.pub=$pub" -o out/lab91/q10-image.arm64 port/lab91/upgrade.go
if ($LASTEXITCODE) { throw 'q10-image failed' }
