"""Download the frozen SEC filing documents for the scope replay."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import time
from urllib.request import Request, urlopen

root = Path(__file__).parent
sources = Path(sys.argv[1])
sources.mkdir(parents=True, exist_ok=True)
agent = os.environ.get('SEC_USER_AGENT')
for manifest in ('manifest.json', 'control-manifest.json'):
    for row in json.loads((root / manifest).read_text()):
        if 'error' in row:
            continue
        ticker = row['ticker']
        destination = sources / f'{ticker}.html'
        if destination.exists():
            data = destination.read_bytes()
        else:
            if not agent:
                raise SystemExit('Set SEC_USER_AGENT to your organisation and contact.')
            time.sleep(0.3)
            request = Request(row['filing_url'], headers={'User-Agent': agent})
            with urlopen(request, timeout=30) as response:
                data = response.read()
        if sha256(data).hexdigest() != row['filing_sha256']:
            raise SystemExit(f'{ticker}: filing hash differs from the frozen source.')
        if not destination.exists():
            destination.write_bytes(data)
        shutil.copyfile(root / 'facts' / f'{ticker}.json', sources / f'{ticker}.json')
