#!/bin/bash
set -e
cd "$(dirname "$0")"
/usr/bin/python3 - <<'PY'
import base64
import hashlib
import json
import shutil
from pathlib import Path

key = json.loads(Path('extension/manifest.json').read_text())['key']
digest = hashlib.sha256(base64.b64decode(key)).hexdigest()[:32]
extension_id = digest.translate(str.maketrans('0123456789abcdef','abcdefghijklmnop'))
directory = Path.home() / 'Library/Application Support/Google/Chrome/NativeMessagingHosts'
directory.mkdir(parents=True, exist_ok=True)
runtime = Path.home() / 'Library/Application Support/Chrome-to-IDM'
runtime.mkdir(parents=True, exist_ok=True)
for name in ('bridge.py', 'discover.py'):
    dest = runtime / name
    temporary = dest.with_suffix('.tmp')
    shutil.copyfile(name, temporary)
    temporary.chmod(0o700)
    temporary.replace(dest)
bridge = runtime / 'bridge.py'
manifest = {
    'name': 'local.chrome_to_idm',
    'description': 'Send Chrome download URLs to IDM through Wine',
    'path': str(bridge),
    'type': 'stdio',
    'allowed_origins': [f'chrome-extension://{extension_id}/'],
}
(directory / 'local.chrome_to_idm.json').write_text(json.dumps(manifest, indent=2))
print(f'Bridge installed for {extension_id}')
PY
