"""Optional QA: pip install pgserver, then python scripts/check_postgres.py.
Uses a NEW disposable database directory; never connects to user data.
pgserver is a QA dependency, not an application dependency.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import pgserver
import psycopg

root=Path(__file__).resolve().parents[1]
out=root/'docs'/'evidence'
out.mkdir(parents=True,exist_ok=True)
server=pgserver.get_server(Path(tempfile.mkdtemp(prefix='questlab-pg-'))/'data',cleanup_mode='delete')
try:
    uri=server.get_uri()
    with psycopg.connect(uri) as conn:
        version=conn.execute('select version()').fetchone()[0]
    env=os.environ.copy()
    env['TEST_DATABASE_URL']=uri.replace('postgresql://','postgresql+psycopg://',1)
    result=subprocess.run([sys.executable,'-m','pytest','-q','--junitxml='+str(out/'pytest-postgresql.xml')],
                          cwd=root,env=env,capture_output=True,text=True)
    (out/'postgresql-tests.txt').write_text(version+'\n\n'+result.stdout+result.stderr,encoding='utf-8')
    print(version)
    print(result.stdout[-3500:])
    sys.exit(result.returncode)
finally:
    server.cleanup()
