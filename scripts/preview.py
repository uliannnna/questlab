"""Adapter for the managed preview CLI; ordinary users run uvicorn directly."""
import argparse
import os
import sys

parser = argparse.ArgumentParser()
parser.add_argument('--host', default='127.0.0.1')
parser.add_argument('--port', default='8000')
args, _ = parser.parse_known_args()
os.environ.setdefault('SEED_DEMO', 'true')
os.execv(sys.executable, [sys.executable, '-m', 'uvicorn', 'app.main:app',
                         '--host', args.host, '--port', args.port, '--no-proxy-headers'])
