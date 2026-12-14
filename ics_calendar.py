"""Calendar from private ICS links (Google Calendar "Secret address in iCal format", iCloud public calendar, Outlook),
in place of the Mac-only HomeViewCalendar.app.

Writes <data_dir>/calendar.json in the same format the Swift helper wrote, every 2 minutes, so server.py reads it
unchanged. Needs: pip install icalendar recurring-ical-events
"""
import json, time, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


def _iso(v):
    if isinstance(v, datetime):
        if v.tzinfo is None:
            v = v.astimezone()
        return v.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), False
    # an all-day date: local midnight
    return datetime(v.year, v.month, v.day).astimezone().astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), True


def fetch(feeds, days=7):
    import icalendar, recurring_ical_events
    start = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=days)
    events, names = [], []
    for f in feeds:
        url = f['url'] if isinstance(f, dict) else f
        name = (f.get('name') if isinstance(f, dict) else '') or 'Calendar'
        if url.startswith('webcal://'):
            url = 'https://' + url[len('webcal://'):]
        req = urllib.request.Request(url, headers={'User-Agent': 'homeview-g4-windows/1.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            cal = icalendar.Calendar.from_ical(r.read())
        names.append(str(cal.get('X-WR-CALNAME') or name))
        for ev in recurring_ical_events.of(cal).between(start, end):
            s_iso, all_day = _iso(ev.get('DTSTART').dt)
            e = ev.get('DTEND')
            e_iso = _iso(e.dt)[0] if e else s_iso
            events.append({'title': str(ev.get('SUMMARY') or 'Event'), 'start': s_iso, 'end': e_iso, 'all_day': all_day,
                           'calendar': str(cal.get('X-WR-CALNAME') or name), 'location': str(ev.get('LOCATION') or '')})
    events.sort(key=lambda e: e['start'])
    return names, events[:60]


def write(path, obj):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, sort_keys=True))
    tmp.replace(path)


def loop(feeds, out_file, every=120):
    while True:
        now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            names, events = fetch(feeds)
            write(out_file, {'ok': True, 'updated': now, 'calendars': names, 'events': events})
        except Exception as e:
            print(time.strftime('%T'), 'calendar:', str(e)[:120], flush=True)
            try:
                old = json.loads(Path(out_file).read_text())
            except Exception:
                old = None
            if not old or not old.get('ok'):
                write(out_file, {'ok': False, 'error': str(e)[:200], 'updated': now})
        time.sleep(every)
