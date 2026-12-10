"""Create a fresh local .env with a random URL-safe database password."""
from pathlib import Path
import secrets

target=Path(__file__).resolve().parents[1]/'.env'
try:
    with target.open('x',encoding='utf-8') as output:
        output.write('POSTGRES_PASSWORD='+secrets.token_urlsafe(32)+'\n'
                     'SEED_DEMO=true\nCOOKIE_SECURE=false\nAPP_BIND=127.0.0.1\nAPP_PORT=8000\n')
    target.chmod(0o600)
    print('Created .env. Keep it private. See README before production deployment.')
except FileExistsError:
    print('.env already exists; no changes made.')
