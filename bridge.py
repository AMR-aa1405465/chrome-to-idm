#!/usr/bin/python3
import json
import re
import struct
import subprocess
import sys
import time
from urllib.parse import urlsplit

from discover import discover


ENTRY = re.compile(r'^\\Software\\DownloadManager\\(\d+)$', re.M | re.I)
VALUE = re.compile(r'^ +(?:(Url0|LocalPath) +REG_SZ|(Downloaded) +REG_NONE) +(.+)$', re.M)


def matching_jobs(installation, url):
    registry = subprocess.run(
        [str(installation.wine), 'reg', 'query', r'HKCU\Software\DownloadManager', '/s'],
        env=installation.environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        errors='replace',
        timeout=5,
        check=True,
    ).stdout
    for section in re.split(r'^HKEY_CURRENT_USER', registry, flags=re.M)[1:]:
        entry = ENTRY.match(section)
        if not entry:
            continue
        values = {text_key or binary_key: value
                  for text_key, binary_key, value in VALUE.findall(section)}
        if values.get('Url0') == url:
            yield entry[1], values


def has_data(prefix, values):
    if any(bytes.fromhex(values.get('Downloaded', ''))):
        return True
    local_path = values.get('LocalPath', '')
    if not local_path.lower().startswith('c:\\'):
        return False
    folder = (prefix / 'drive_c' / local_path[3:].replace('\\', '/')).resolve()
    if 'DwnlData' not in folder.parts or not folder.is_relative_to(prefix.resolve()):
        return False
    try:
        return any(file.is_file() and file.suffix.lower() != '.log' and
                   file.stat().st_size > 0 for file in folder.iterdir())
    except FileNotFoundError:
        return False


def send_to_idm():
    length, = struct.unpack('=I', sys.stdin.buffer.read(4))
    if length > 65536:
        raise ValueError('Download URL is too long.')
    request = json.loads(sys.stdin.buffer.read(length))
    url = request['url']
    verify = request.get('verify') is True
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        raise ValueError('Only HTTP and HTTPS download URLs are supported.')
    installation = discover()
    existing = {number for number, _ in matching_jobs(installation, url)} if verify else set()
    process = subprocess.Popen(
        [str(installation.wine), str(installation.idm), '/d', url, '/n'],
        env=installation.environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if process.wait(timeout=10) != 0:
        raise ValueError('Wine reported an error opening IDM.')
    if verify:
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            for number, values in matching_jobs(installation, url):
                if number not in existing and has_data(installation.prefix, values):
                    return {'ok': True, 'started': True}
            time.sleep(0.25)
        return {'ok': False, 'error': 'No IDM progress confirmed. Chrome kept the download.'}
    return {'ok': True}


if __name__ == '__main__':
    try:
        response = send_to_idm()
    except subprocess.TimeoutExpired:
        response = {'ok': False, 'error': 'Wine did not return promptly. Check IDM and Chrome.'}
    except (ValueError, KeyError, TypeError, OSError, struct.error, subprocess.CalledProcessError) as error:
        response = {'ok': False, 'error': str(error)}
    data = json.dumps(response).encode()
    sys.stdout.buffer.write(struct.pack('=I', len(data)) + data)
