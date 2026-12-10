"""Read-only health probe. Exit 0 when ready, exit 1 on error; suitable for cron."""
import argparse
import json
import sys
import urllib.request

parser=argparse.ArgumentParser()
parser.add_argument('--url',default='http://127.0.0.1:8000/api/health')
args=parser.parse_args()
try:
    with urllib.request.urlopen(args.url,timeout=5) as response:
        data=json.load(response)
        if response.status!=200 or data.get('status')!='ok':
            raise RuntimeError('Application is not ready')
    print(json.dumps(data,ensure_ascii=False))
except Exception as error:
    print('HEALTH CHECK FAILED: '+str(error),file=sys.stderr)
    sys.exit(1)
