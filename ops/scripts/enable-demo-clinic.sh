#!/bin/bash
# Add one owner-approved fictional clinic to the existing demo-payment allowlist.
set -euo pipefail
umask 077
clinic=${1:?clinic id required}; [[ "$clinic" =~ ^[1-9][0-9]*$ ]] || exit 2
code=${2:?clinic code required}
[[ "$code" =~ ^[[:alnum:]一-龥_-]+$ ]] || exit 2
runtime=/opt/andrew-dental/private/IntegrationRuntime
release=$(cat "$runtime/release")
target=/opt/andrew-dental/releases/$release
before=$(docker inspect --format '{{.Id}}' adc-isolated-loopback-mysql-1)
backup="$runtime/runtime.env.before-clinic-$clinic"
test -e "$backup" || cp "$runtime/runtime.env" "$backup"
python3 - "$runtime/runtime.env" "$code" <<'PY'
import pathlib,sys,shlex
p=pathlib.Path(sys.argv[1]);lines=p.read_text().splitlines()
assert sum(x.startswith('ADC_DEMO_PAYMENTS_CLINICS=') for x in lines)==1
assert 'ADC_DEMO_PAYMENTS_ENABLED=true' in lines
values=next(x.split('=',1)[1].strip("'\"") for x in lines if x.startswith('ADC_DEMO_PAYMENTS_CLINICS=')).split(',')
values=list(dict.fromkeys(values+[sys.argv[2]]))
p.write_text('\n'.join('ADC_DEMO_PAYMENTS_CLINICS='+shlex.quote(','.join(values)) if x.startswith('ADC_DEMO_PAYMENTS_CLINICS=') else x for x in lines)+'\n')
PY
set -a; . "$runtime/runtime.env"; set +a
if ! docker compose --project-name adc-isolated-loopback -f "$target/ops/compose/compose.prod.yaml" -f "$target/ops/compose/compose.offline.yaml" up -d --no-deps --no-build --pull never --wait --wait-timeout 180 backend </dev/null; then
 cp "$backup" "$runtime/runtime.env"
 set -a; . "$runtime/runtime.env"; set +a
 docker compose --project-name adc-isolated-loopback -f "$target/ops/compose/compose.prod.yaml" -f "$target/ops/compose/compose.offline.yaml" up -d --no-deps --no-build --pull never --wait backend </dev/null
 exit 1
fi
test "$before" = "$(docker inspect --format '{{.Id}}' adc-isolated-loopback-mysql-1)"
echo 'Fictional clinic payment allowlist updated; database preserved; no real payment enabled'
