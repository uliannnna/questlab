"""Verify PostgreSQL recovery into a NEW database; never restore over working data."""
import argparse
import json
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', required=True)
    parser.add_argument('--directory', default='.')
    parser.add_argument('--output', default='test-results/backup-restore.json')
    args = parser.parse_args()
    prefix = ['docker', 'compose', '-p', args.project, '--env-file', '.env', 'exec', '-T', 'db']
    def run(command, payload=None):
        return subprocess.run(prefix + command, cwd=args.directory, input=payload, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, check=True).stdout
    name = 'questlab_restore_check_' + uuid.uuid4().hex[:12]
    dump = run(['pg_dump', '-U', 'questlab', '-d', 'questlab', '--no-owner', '--no-acl'])
    assert len(dump) > 100
    run(['createdb', '-U', 'questlab', name])
    # Only the randomly named new database is a restoration target.
    assert name.startswith('questlab_restore_check_') and name != 'questlab'
    run(['psql', '-U', 'questlab', '-d', name, '-v', 'ON_ERROR_STOP=1'], dump)
    tables = run(['psql', '-U', 'questlab', '-d', 'questlab', '-Atc',
                  "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"]).decode().splitlines()
    counts = {}
    for table in tables:
        assert table.replace('_', '').isalnum()
        values = [int(run(['psql', '-U', 'questlab', '-d', db, '-Atc', f'SELECT count(*) FROM "{table}"']).strip())
                  for db in ['questlab', name]]
        assert values[0] == values[1], table
        counts[table] = values[0]
    result = {'checked_at': datetime.now(timezone.utc).isoformat(), 'passed': True,
              'dump_bytes': len(dump), 'restored_database': name, 'matching_row_counts': counts,
              'original_database_modified': False, 'backup_contents_published': False}
    output = Path(args.output);output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
