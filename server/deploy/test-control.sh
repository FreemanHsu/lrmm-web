#!/bin/bash
# Offline only. Do not run main, launchctl, PostgreSQL, lrmm or network tools.
set -eu
cd -P "$(dirname "$0")"
/bin/bash -n ./control
export PGHOST=example.invalid PGSERVICE=disallowed PGOPTIONS=ignored
. ./control
[[ -z ${PGHOST+x} && -z ${PGSERVICE+x} && -z ${PGOPTIONS+x} ]] || die 'inherited PG environment'
safe_path /Users/example/candidate-1.0
safe_path /opt/homebrew/opt/postgresql@17/bin
for path in "/" "./tmp" "/tmp/../old" "/tmp/x/" "/tmp//y" "/tmp/./x" "/tmp/.." "/x y" "/tmp/b&c" "/tmp/a'b"; do
    if safe_path "$path"; then die 'accepted unsafe path'; fi
done
root=/Users/example/candidate
label=local.lrmm.candidate.0123456789abcdef
tasks=$root/var/s1/candidate/launch.log
for kind in supervised scheduled; do
    xml=$(definition "$kind")
    printf '%s\n' "$xml" | plutil -lint - >/dev/null
    [[ $xml == *"<string>$label.$kind</string>"* &&
       $xml == *"<string>$root/control</string><string>$kind</string>"* &&
       $xml == *"<string>$root</string>"* && $xml != *Password* ]] || die 'unexpected launchd definition'
    if [[ $kind == supervised ]]; then
        [[ $xml == *KeepAlive* && $xml == *ThrottleInterval* && $xml != *StartInterval* ]] || die 'missing restart policy'
    else
        [[ $xml == *StartInterval* && $xml == *21600* && $xml != *KeepAlive* ]] || die 'invalid backup interval'
    fi
done
for required in 'lrmm_s1_candidate' '/healthz' 'listen_addresses = '\'\' 'port = 55437' 'unix_socket_permissions = 0700' 'pg_control_system()' 'pg_controldata' 'system_identifier' 'restored.json' 'pg_ctl' 'live_database postgres' 'gui/$UID'; do
    grep -F "$required" ./control >/dev/null || die "missing $required"
done
if grep -Eq '(^|[ ;])(sudo|ssh|shutdown|reboot|pkill|killall|rm|python3?) |launchctl (unload|load|disable|enable)|lrmm_s1_(play|e2e|v03|test)|/Library/LaunchDaemons' ./control; then
    die 'unexpected command or target'
fi
echo 'PASS: bash syntax, paths, PG environment, two LaunchAgents and target checks'
