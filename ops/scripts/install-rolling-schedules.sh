#!/bin/bash
set -euo pipefail
umask 077
upload=/home/ubuntu/adc-upload/rolling-schedules-20261128
home=/opt/andrew-dental/private/RollingSchedules
python3 - "$upload" <<'PY'
import pathlib,json,sys,hashlib
p=pathlib.Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text())
for name,digest in m.items():
 assert name in ('maintain-demo-schedules.py','rolling-config.json')
 assert hashlib.file_digest((p/name).open('rb'),'sha256').hexdigest()==digest
c=json.loads((p/'rolling-config.json').read_text())
assert c['purpose']=='owner-approved-cloud-synthetic-integration-only-20261124'
assert c['state_directory']=='/opt/andrew-dental/private/RollingSchedules'
assert len(c['doctors'])==5 and len(c['clinics'])==2
PY
install -d -m 700 "$home"
install -m 700 "$upload/maintain-demo-schedules.py" "$home/maintain-demo-schedules.py"
install -m 600 "$upload/rolling-config.json" "$home/config.json"
if test -f "$upload/accounts.json"; then
 install -m 600 "$upload/accounts.json" "$home/accounts.json"
 rm -f -- "$upload/accounts.json"
fi
test -f "$home/accounts.json"
cat >/etc/cron.d/adc-rolling-schedules <<'CRON'
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
*/30 * * * * root /usr/bin/python3 /opt/andrew-dental/private/RollingSchedules/maintain-demo-schedules.py --config /opt/andrew-dental/private/RollingSchedules/config.json >>/opt/andrew-dental/private/RollingSchedules/maintenance.log 2>&1
CRON
chmod 644 /etc/cron.d/adc-rolling-schedules
python3 "$home/maintain-demo-schedules.py" --config "$home/config.json"
