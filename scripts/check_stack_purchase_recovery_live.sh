#!/bin/sh
# T553 root-only: preflight before creating owned local forwards; no HTTP gateway.
set -eu
cd "$(dirname "$0")/.."
python_bin="${LRMM_PYTHON:-python3}"
for argument in "$@"; do
 case "$argument" in
  -h|--help|--print-source-digest|--preflight-only)
   exec "$python_bin" -B tests/browser/test_stack_purchase_recovery_live.py "$@" ;;
 esac
done
"$python_bin" -B - "$@" <<'PY'
import subprocess, sys
args=sys.argv[1:]
flag='--execute-one-stack-purchase-recovery'
if args.count(flag)!=1: raise SystemExit('Explicit T553 execution mode required')
args=[('--preflight-only' if a==flag else a) for a in args]
subprocess.run([sys.executable,'-B','tests/browser/test_stack_purchase_recovery_live.py',*args],check=True)
PY
socket_dir=$(mktemp -d /tmp/lrmm-stack-purchase-recovery-ssh.XXXXXX)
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
"$python_bin" -B tests/browser/test_stack_purchase_recovery_live.py "$@"
