"""Small helpers that let the HomeView host run on Windows as well as on macOS.

The original project assumed a Mac host. This module keeps the Mac behaviour and adds the Windows equivalents, so the
rest of the code can ask one place: which Chrome, which fonts, how to stop a stale process, how to format a date.
"""
import os, subprocess, sys
from pathlib import Path

IS_WIN = sys.platform.startswith('win')
IS_MAC = sys.platform == 'darwin'


def default_chrome():
    if IS_MAC:
        return '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    if IS_WIN:
        for base in (os.environ.get('PROGRAMFILES', r'C:\Program Files'), os.environ.get('PROGRAMFILES(X86)', r'C:\Program Files (x86)'),
                     os.environ.get('LOCALAPPDATA', '')):
            p = Path(base) / 'Google' / 'Chrome' / 'Application' / 'chrome.exe'
            if base and p.exists():
                return str(p)
        return r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    for p in ('/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'):
        if Path(p).exists():
            return p
    return 'google-chrome'


def default_data_dir():
    if IS_MAC:
        return '~/Library/Application Support/HomeView/data'
    if IS_WIN:
        return str(Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'HomeView' / 'data')
    return '~/.local/share/homeview/data'


# Fonts for the pop-ups drawn by overlays.py. Each entry: (path, weight it stands for). A variable font (one file with a
# Weight axis) is listed once with weight None. The first family whose files exist wins.
_WIN_FONTS = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
FONT_FAMILIES = [
    # macOS: San Francisco, variable
    {'regular': [('/System/Library/Fonts/SFNS.ttf', None)], 'rounded': [('/System/Library/Fonts/SFNSRounded.ttf', None)]},
    # Windows 11: Segoe UI Variable
    {'regular': [(str(_WIN_FONTS / 'SegUIVar.ttf'), None)], 'rounded': [(str(_WIN_FONTS / 'SegUIVar.ttf'), None)]},
    # Windows 10: static Segoe UI files
    {'regular': [(str(_WIN_FONTS / 'segoeuil.ttf'), 300), (str(_WIN_FONTS / 'segoeui.ttf'), 400),
                 (str(_WIN_FONTS / 'seguisb.ttf'), 600), (str(_WIN_FONTS / 'segoeuib.ttf'), 700), (str(_WIN_FONTS / 'seguibl.ttf'), 900)]},
    # Linux (for testing): DejaVu Sans
    {'regular': [('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 400), ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 700)]},
]


def font_file(weight, rounded=False):
    """(path, is_variable) of the best font file for this weight."""
    for fam in FONT_FAMILIES:
        files = [(p, w) for p, w in fam.get('rounded' if rounded and 'rounded' in fam else 'regular', []) if Path(p).exists()]
        if not files:
            continue
        if files[0][1] is None:
            return files[0][0], True
        return min(files, key=lambda f: abs(f[1] - weight))[0], False
    raise FileNotFoundError('No usable font found for the pop-ups. Set "fonts" in config.json.')


def kill_matching(fragment):
    """Stop every process whose command line contains `fragment` (a stale headless Chrome holding its profile lock)."""
    try:
        import psutil
        for p in psutil.process_iter(['cmdline']):
            try:
                if fragment in ' '.join(p.info.get('cmdline') or []):
                    p.kill()
            except Exception:
                pass
        return
    except ImportError:
        pass
    if IS_WIN:
        ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*" + fragment.replace("'", "''") +
              "*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }")
        subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True)
    else:
        subprocess.run(['pkill', '-f', fragment], capture_output=True)


def strf(dt, fmt):
    """strftime that also understands %-d and %-I (no leading zero) on Windows, where they do not exist."""
    fmt = fmt.replace('%-d', str(dt.day)).replace('%-I', str(int(dt.strftime('%I')))).replace('%-H', str(dt.hour))
    return dt.strftime(fmt)
