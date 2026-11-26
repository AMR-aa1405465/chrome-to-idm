from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess

HOME = Path.home()
SUPPORT = HOME / 'Library/Application Support'
WINE_NAMES = ('wine', 'wine64')
IDM_NAME = 'IDMan.exe'


@dataclass(frozen=True)
class Installation:
    wine: Path
    prefix: Path
    idm: Path

    def environment(self):
        return {**os.environ, 'WINEPREFIX': str(self.prefix), 'WINEDEBUG': '-all'}


def output(command):
    try:
        return subprocess.run(command, capture_output=True, text=True, errors='replace',
                              timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ''


def prefix_for(executable):
    if not executable.is_file():
        return None
    for parent in executable.parents:
        if parent.name.lower() == 'drive_c' and (parent.parent / 'system.reg').is_file():
            return parent.parent
    return None


def executable_wine(candidates):
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def running_installation():
    processes = output(['/bin/ps', '-axo', 'uid=,pid=,comm='])
    for line in processes.splitlines():
        fields = line.strip().split(None, 2)
        if len(fields) != 3:
            continue
        uid, pid, command = fields
        if uid != str(os.getuid()) or not command.lower().endswith(IDM_NAME.lower()):
            continue
        files = [Path(line[1:]) for line in
                 output(['/usr/sbin/lsof', '-a', '-p', pid, '-d', 'txt', '-Fn']).splitlines()
                 if line.startswith('n')]
        idm = next((path for path in files if path.name.lower() == IDM_NAME.lower()), None)
        if idm is None or (prefix := prefix_for(idm)) is None:
            continue
        # Wine maps its own ntdll alongside the Windows executable. Use its matching loader.
        for path in files:
            if not re.fullmatch(r'ntdll\.(dll|so)', path.name, re.I):
                continue
            wine = executable_wine(parent.parent / 'bin' / name
                                   for parent in path.parents
                                   if parent.name in ('lib', 'lib64')
                                   for name in WINE_NAMES)
            if wine:
                return Installation(wine, prefix, idm)
    return None


def installed_wine():
    lookup_path = os.pathsep.join(filter(None, [
        os.environ.get('PATH'), '/opt/homebrew/bin', '/usr/local/bin', '/opt/local/bin',
    ]))
    for name in WINE_NAMES:
        if path := shutil.which(name, path=lookup_path):
            yield Path(path)
    patterns = ('Contents/Resources/**/bin/wine', 'Contents/Resources/**/bin/wine64',
                'Contents/SharedSupport/**/bin/wine', 'Contents/MacOS/wine')
    apps = [app for root in (Path('/Applications'), HOME / 'Applications')
            for app in root.glob('*') if 'wine' in app.name.lower() and app.suffix == '.app']
    apps.extend(Path(path) for path in output([
        '/usr/bin/mdfind', 'kMDItemFSName == "*wine*.app"cd',
    ]).splitlines())
    for app in dict.fromkeys(apps):
        for pattern in patterns:
            yield from app.glob(pattern)
    for path in output(['/usr/bin/mdfind', 'kMDItemFSName == "wine"cd || kMDItemFSName == "wine64"cd']).splitlines():
        candidate = Path(path)
        if candidate.parent.name == 'bin':
            yield candidate


def installed_idm():
    roots = [HOME / '.wine']
    if configured := os.environ.get('WINEPREFIX'):
        roots.insert(0, Path(configured).expanduser())
    for container in (HOME / '.local/share/wineprefixes', SUPPORT / 'Wine',
                      SUPPORT / 'CrossOver/Bottles', SUPPORT / 'Whisky/Bottles'):
        roots.extend(container.glob('*'))
    for root in roots:
        drive = root / 'drive_c'
        for program_files in ('Program Files (x86)', 'Program Files'):
            yield drive / program_files / 'Internet Download Manager' / IDM_NAME
        if drive.is_dir():
            yield from drive.glob(f'*/Internet Download Manager/{IDM_NAME}')
    for path in output(['/usr/bin/mdfind', 'kMDItemFSName == "IDMan.exe"cd']).splitlines():
        yield Path(path)


def discover():
    running = running_installation()
    if running:
        return running
    wine = executable_wine(installed_wine())
    if not wine:
        raise ValueError('Wine could not be found. Open IDM in Wine and try again.')
    for idm in installed_idm():
        if prefix := prefix_for(idm):
            return Installation(wine, prefix, idm)
    raise ValueError('IDM could not be found. Open IDM in Wine and try again.')
