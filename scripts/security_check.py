"""HTTP acceptance checks against an isolated demo stack; no real user data."""
import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
import httpx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    parser.add_argument('--output', default='test-results/security-http.json')
    args = parser.parse_args()
    checks = {}
    with httpx.Client(base_url=args.url, timeout=20, trust_env=False) as owner, httpx.Client(base_url=args.url, timeout=20, trust_env=False) as stranger:
        health = owner.get('/api/health')
        checks['security_headers'] = (health.headers.get('x-content-type-options') == 'nosniff'
            and "object-src 'none'" in health.headers.get('content-security-policy', ''))
        checks['api_not_cached'] = health.headers.get('cache-control') == 'no-store'
        checks['anonymous_author_rejected'] = owner.get('/api/author/quests').status_code == 401
        checks['cross_origin_write_rejected'] = owner.post('/api/auth/login', json={}, headers={'Origin': 'https://other.invalid'}).status_code == 403
        checks['oversized_body_rejected'] = owner.post('/api/auth/login', content=b'x' * 250001).status_code == 413
        checks['sql_injection_login_rejected'] = owner.post('/api/auth/login', json={'email': "' OR 1=1 --", 'password': 'not-a-real-password'}).status_code in (401, 422)
        suffix = uuid.uuid4().hex[:12]
        for client, role in [(owner, 'owner'), (stranger, 'other')]:
            response = client.post('/api/auth/register', json={'email': f'{role}-{suffix}@test.local', 'name': 'Проверка безопасности', 'password': uuid.uuid4().hex})
            response.raise_for_status()
            checks[f'{role}_cookie_httponly_samesite'] = ('HttpOnly' in response.headers['set-cookie'] and 'SameSite=lax' in response.headers['set-cookie'])
        quest = owner.post('/api/author/quests', json={'title': 'Проверка прав доступа', 'description': 'Изолированный технический сценарий проверки.', 'steps': [{'title': 'Проверка', 'question': 'Введите секретное слово из задания автора.', 'answer': 'private-answer-' + suffix}]}).json()
        quest_id = quest['id']
        checks['foreign_quest_read_rejected'] = stranger.get(f'/api/author/quests/{quest_id}').status_code == 404
        checks['foreign_publish_rejected'] = stranger.post(f'/api/author/quests/{quest_id}/publish').status_code == 404
        owner.post(f'/api/author/quests/{quest_id}/publish').raise_for_status()
        catalog = stranger.get('/api/quests')
        checks['catalog_does_not_expose_answers'] = ('private-answer-' + suffix) not in catalog.text
        run = stranger.post('/api/runs/join', json={'code': quest['code']});run.raise_for_status()
        checks['active_run_does_not_expose_answers'] = ('private-answer-' + suffix) not in run.text
        checks['foreign_run_rejected'] = owner.get(f"/api/runs/{run.json()['id']}").status_code == 404
        old_cookie = owner.cookies.get('questlab_session')
        owner.post('/api/auth/logout').raise_for_status()
        owner.cookies.set('questlab_session', old_cookie)
        checks['logout_revokes_session'] = owner.get('/api/author/quests').status_code == 401
    result = {'checked_at': datetime.now(timezone.utc).isoformat(), 'checks': checks,
              'passed': all(checks.values()), 'scope': 'Targeted controls; not a penetration-test certificate'}
    output = Path(args.output);output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
