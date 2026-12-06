#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python_bin="${LRMM_PYTHON:-python3}"
"$python_bin" -c 'import sys; sys.path.insert(0,"gateway"); from settings import account,WEB; account(); assert (WEB/"world.json").is_file(), "Missing assets: run local setup or tools/build_preview.py"'
socket_dir=$(mktemp -d /tmp/lrmm-web-ssh.XXXXXX)
control="$socket_dir/control"
ssh_host="${LRMM_SSH_HOST:-mini}"
cleanup() {
 if [ -S "$control" ]; then ssh -S "$control" -O exit "$ssh_host" >/dev/null 2>&1 || true; fi
 rmdir "$socket_dir" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
ssh -fNT -M -S "$control" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
 -L 127.0.0.1:34005:127.0.0.1:22005 -L 127.0.0.1:33286:127.0.0.1:21286 \
 -L 127.0.0.1:33167:127.0.0.1:20167 -L 127.0.0.1:33168:127.0.0.1:20168 "$ssh_host"
"$python_bin" gateway/standalone.py
