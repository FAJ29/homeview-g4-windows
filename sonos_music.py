"""Sonos as the music source, in place of the Mac's Spotify app.

Talks to the speaker on the local network with SoCo (pip install soco). No account and no cloud: the speaker answers
UPnP requests on port 1400. Returns the same dictionary shape server.py used for Spotify, so the Now Playing and
Lyrics screens work unchanged.
"""
import time

_speaker = {'dev': None, 'at': 0}


def _get(conf):
    """The configured speaker (by IP or room name), or the first coordinator found. Cached; rediscovered every 10 min."""
    import soco
    if _speaker['dev'] is not None and time.time() - _speaker['at'] < 600:
        return _speaker['dev']
    dev = None
    if conf.get('ip'):
        dev = soco.SoCo(conf['ip'])
    else:
        found = soco.discover(timeout=3) or set()
        room = (conf.get('room') or '').strip().lower()
        for d in sorted(found, key=lambda d: d.player_name):
            if room and d.player_name.lower() == room:
                dev = d; break
        if dev is None and found:
            dev = next(iter(sorted(found, key=lambda d: d.player_name)))
    if dev is not None:
        dev = dev.group.coordinator if dev.group else dev
    _speaker['dev'] = dev; _speaker['at'] = time.time()
    return dev


def _secs(hms):
    try:
        h, m, s = (int(x) for x in str(hms).split(':'))
        return h * 3600 + m * 60 + s
    except Exception:
        return 0


def poll(conf):
    dev = _get(conf)
    if dev is None:
        return None
    info = dev.get_current_transport_info()
    track = dev.get_current_track_info()
    title = (track.get('title') or '').strip()
    if not title or title.lower() in ('tv', 'line-in', 'line in', 'hdmi arc'):
        return None
    st = {'PLAYING': 'playing', 'TRANSITIONING': 'playing', 'PAUSED_PLAYBACK': 'paused'}.get(info.get('current_transport_state'), 'paused')
    art = track.get('album_art') or ''
    return {'id': 'spotify', 'name': dev.player_name or 'Sonos', 'available': True, 'state': st, 'title': title,
            'artist': track.get('artist') or '', 'album': track.get('album') or '', 'art_remote': art, 'art_url': art,
            'volume': dev.volume / 100.0, 'duration': float(_secs(track.get('duration'))), 'position': float(_secs(track.get('position'))),
            'polled': time.time(), 'source': 'sonos'}


def cmd(conf, cmd, value=None):
    dev = _get(conf)
    if dev is None:
        return {'ok': False, 'error': 'no Sonos speaker found'}
    try:
        if cmd == 'play': dev.play()
        elif cmd == 'pause': dev.pause()
        elif cmd == 'toggle':
            dev.pause() if dev.get_current_transport_info().get('current_transport_state') == 'PLAYING' else dev.play()
        elif cmd == 'next': dev.next()
        elif cmd == 'previous': dev.previous()
        elif cmd == 'volume' and value is not None: dev.volume = int(max(0, min(100, value)))
        elif cmd == 'louder': dev.volume = min(100, dev.volume + 8)
        elif cmd == 'quieter': dev.volume = max(0, dev.volume - 8)
        else:
            return {'ok': False, 'error': 'unknown music command'}
        return {'ok': True, 'error': ''}
    except Exception as e:
        _speaker['dev'] = None
        return {'ok': False, 'error': str(e)[:120]}
