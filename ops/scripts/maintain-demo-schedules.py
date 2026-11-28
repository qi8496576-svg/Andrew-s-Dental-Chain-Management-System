#!/usr/bin/env python3
"""Maintain owner-approved fictional rolling shifts through normal authorized APIs."""
import argparse, datetime as dt, http.cookiejar, json, pathlib, urllib.request, urllib.error, urllib.parse, uuid
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('Asia/Shanghai')
WORKDAYS = [{0, 1, 3, 4, 5}, {0, 2, 3, 5, 6}, {1, 2, 4, 5, 6}, {0, 1, 2, 4, 6}, {0, 2, 3, 4, 5}]
SHIFTS = [('09:00:00', '12:00:00'), ('14:00:00', '17:00:00')]
MARKER = 'ADC_ROLLING_V1'

def roster(today, doctors, clinics):
    result = []
    for offset in range(7):
        day = today + dt.timedelta(days=offset)
        for index, doctor in enumerate(doctors):
            if day.weekday() not in WORKDAYS[index]:
                continue
            clinic = clinics[(index + day.weekday()) % len(clinics)]
            for start, end in SHIFTS:
                result.append(dict(dentist_id=doctor, clinic_id=clinic, schedule_date=day.isoformat(), start_time=start, end_time=end, slot_minutes=20, note=MARKER+' 虚构门店轮班；每周休息两天。'))
    return result

def signature(row):
    return tuple(str(row[k]) for k in ('dentist_id', 'clinic_id', 'schedule_date', 'start_time', 'end_time', 'slot_minutes'))

def main():
    import fcntl
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    config = json.loads(pathlib.Path(args.config).read_text())
    if config['purpose'] != 'owner-approved-cloud-synthetic-integration-only-20261124':
        raise RuntimeError('This tool only manages the owner-approved fictional environment')
    home = pathlib.Path(config['state_directory']); home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (home/'lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(config, home)

def run(config, home):
    accounts = json.loads(pathlib.Path(config['accounts_file']).read_text())
    account = accounts[config.get('account', 'frontdesk')]
    origin = config['origin'].rstrip('/')
    if origin != 'https://andrewdental.cn':
        raise RuntimeError('Unexpected configured origin')
    cookies = http.cookiejar.CookieJar()
    client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
    csrf = None
    journal_file = home/'commands.json'
    journal = json.loads(journal_file.read_text()) if journal_file.exists() else {}
    def save():
        tmp = home/'commands.json.new'
        tmp.write_text(json.dumps(journal)); tmp.chmod(0o600); tmp.replace(journal_file)
    def request(method, endpoint, body=None, key=None):
        headers = {'Origin': origin}
        if csrf: headers['X-CSRF-Token'] = csrf
        if key: headers['Idempotency-Key'] = key
        if body is not None: headers['Content-Type'] = 'application/json'
        req = urllib.request.Request(origin+'/api/v1'+endpoint, data=None if body is None else json.dumps(body, separators=(',', ':')).encode(), headers=headers, method=method)
        try:
            with client.open(req, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            try: code = json.load(error).get('code', 'API_ERROR')
            except ValueError: code = 'API_ERROR'
            raise RuntimeError('API status '+str(error.code)+' '+code) from None
    def write(name, endpoint, body):
        previous = journal.get(name)
        if previous and previous.get('done'): return previous['result']
        if not previous:
            journal[name] = {'key': str(uuid.uuid4()), 'endpoint': endpoint, 'body': body}; save()
        command = journal[name]
        if command['endpoint'] != endpoint or command['body'] != body:
            raise RuntimeError('Original command must be reconciled before changing its payload')
        result = request('POST', endpoint, command['body'], command['key'])
        command.update(done=True, result=result); save()
        return result
    def catalog(kind, query):
        result, cursor = [], None
        while True:
            params = {**query, 'limit': '100'}
            if cursor: params['cursor'] = cursor
            page = request('GET', '/'+kind+'?'+urllib.parse.urlencode(params))
            result.extend(page['items']); cursor = page.get('next_cursor')
            if not cursor: return result
    csrf = request('GET', '/auth/csrf')['csrf_token']
    session = request('POST', '/auth/staff-sessions', account)
    csrf = session['csrf_token']
    today = dt.datetime.now(ZONE).date()
    start = today.isoformat()+'T00:00:00+08:00'
    end = (today+dt.timedelta(days=35)).isoformat()+'T00:00:00+08:00'
    schedules, protected = [], set()
    for clinic in config['clinics']:
        schedules.extend(catalog('schedules', {'clinic_id': clinic, 'start': start, 'end': end}))
        for appointment in catalog('appointments', {'clinic_id': clinic, 'start': start, 'end': end}):
            if appointment['status'] != 'CANCELLED': protected.add(appointment['schedule_id'])
    desired = roster(today, config['doctors'], config['clinics'])
    desired_keys = {signature(row) for row in desired}
    now = dt.datetime.now(ZONE)
    report = dict(date=today.isoformat(),last_day=(today+dt.timedelta(days=6)).isoformat(),created=0,suspended=0,protected=0,conflicts=0,errors=[])
    for row in schedules:
        if row['schedule_status'] != 'NORMAL' or signature(row) in desired_keys: continue
        note = row.get('note') or ''
        if row['dentist_id'] not in config['doctors'] or not any(marker in note for marker in (MARKER, '演示门店预约排班', '云端虚构联调医生排班')): continue
        begins = dt.datetime.fromisoformat(row['schedule_date']+'T'+row['start_time']).replace(tzinfo=ZONE)
        if row['schedule_id'] in protected or begins <= now:
            report['protected'] += 1; continue
        try:
            write('suspend-'+row['schedule_id'], '/schedules/'+row['schedule_id']+'/suspend', {'reason':'调整虚构门店轮休及滚动七天安排；保留历史班次。'})
            row['schedule_status'] = 'SUSPENDED'; report['suspended'] += 1
        except RuntimeError as error: report['errors'].append(str(error))
    for row in desired:
        if dt.datetime.fromisoformat(row['schedule_date']+'T'+row['start_time']).replace(tzinfo=ZONE) <= now: continue
        if any(x['schedule_status']=='NORMAL' and signature(x)==signature(row) for x in schedules): continue
        if any(x['schedule_status']=='NORMAL' and x['dentist_id']==row['dentist_id'] and x['schedule_date']==row['schedule_date'] and x['start_time']<row['end_time'] and row['start_time']<x['end_time'] for x in schedules):
            report['conflicts'] += 1; continue
        name = 'create-'+'-'.join(signature(row))
        try:
            saved = write(name, '/schedules', row)
            schedules.append(saved); report['created'] += 1
        except RuntimeError as error: report['errors'].append(str(error))
    (home/'last-result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False))
    if report['errors']: raise SystemExit(1)

if __name__ == '__main__': main()
