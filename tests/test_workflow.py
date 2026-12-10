"""Business and access rules, against SQLite or an explicit disposable PostgreSQL DB."""
import os
import time
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.database import Base, Session, User, Attempt, Run
from app.main import create_app
from app.security import normalize_answer

PASSWORD='StrongPassword2026!'
BODY={'title':'Тестовый маршрут','description':'Три вопроса для проверки работы квеста.',
      'category':'Логика','minutes':12,'steps':[
       {'title':'Первый этап','question':'Какое число идёт после 2 и 4 при удвоении?', 'answer':'8','hint':'Удвойте четыре'},
       {'title':'Второй этап','question':'Как по-русски назвать зелёное хвойное дерево?', 'answer':'Ёлка','hint':'Растёт в лесу'},
       {'title':'Третий этап','question':'Сколько будет два плюс три? Введите число.', 'answer':'5','hint':''}]}


@pytest.fixture
def app(tmp_path):
    url=os.getenv('TEST_DATABASE_URL',f'sqlite:///{tmp_path}/test.db')
    instance=create_app(url,seed_demo=False)
    if os.getenv('TEST_DATABASE_URL'):
        # The environment variable must name a disposable test-only database.
        Base.metadata.drop_all(instance.state.engine)
    return instance


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def register(client,email='author@test.local',name='Автор'):
    r=client.post('/api/auth/register',json={'email':email,'password':PASSWORD,'name':name})
    assert r.status_code==201,r.text
    return r.json()


def setup_quest(client,publish=True):
    register(client)
    r=client.post('/api/author/quests',json=BODY)
    assert r.status_code==201,r.text
    q=r.json()
    if publish:
        assert client.post(f"/api/author/quests/{q['id']}/publish").status_code==200
    return q


def player(app,email='player@test.local',name='Игрок'):
    c=TestClient(app)
    register(c,email,name)
    return c


def join(c,q):
    r=c.post('/api/runs/join',json={'code':q['code'].lower()})
    assert r.status_code==200,r.text
    return r.json()


def answer(c,run,value,step_id=None):
    return c.post(f"/api/runs/{run['id']}/answer",json={'step_id':step_id or run['step']['id'],'answer':value})


def test_full_author_player_lifecycle(client,app):
    q=setup_quest(client)
    p=player(app)
    r=join(p,q)
    wrong=answer(p,r,'0').json()
    assert not wrong['correct'] and wrong['run']['current']==0
    r=wrong['run']
    r=p.post(f"/api/runs/{r['id']}/hint",json={'step_id':r['step']['id']}).json()
    assert r['hints']==1 and r['step']['hint']=='Удвойте четыре'
    for value in [' 8 ',' еЛКА ','5']:
        response=answer(p,r,value)
        assert response.status_code==200,response.text
        assert response.json()['correct']
        r=response.json()['run']
    assert r['finished'] and r['score']==270 and r['step'] is None
    rows=client.get(f"/api/author/quests/{q['id']}/results").json()
    assert rows[0]['finished'] and rows[0]['score']==270
    assert client.get(f"/api/author/quests/{q['id']}/results.csv").status_code==200


def test_answers_and_future_questions_not_in_player_payload(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    assert 'answer' not in r['step'] and r['step']['hint'] is None
    assert 'хвойное' not in str(r) and 'два плюс три' not in str(r)
    assert 'answer' not in str(p.get('/api/quests').json())
    assert p.get(f"/api/author/quests/{q['id']}").status_code==404


def test_owner_isolation_for_edit_stats_publish_delete(client,app):
    q=setup_quest(client,publish=False);p=player(app)
    root=f"/api/author/quests/{q['id']}"
    for method,suffix,body in [('GET','',None),('PUT','',BODY),('DELETE','',None),
                               ('POST','/publish',None),('GET','/results',None),
                               ('POST','/copy',None),('POST','/archive',None),('GET','/results.csv',None)]:
        response=p.request(method,root+suffix,json=body) if body else p.request(method,root+suffix)
        assert response.status_code==404


def test_run_isolation(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    assert client.get(f"/api/runs/{r['id']}").status_code==404
    assert answer(client,r,'8').status_code==404
    assert client.post(f"/api/runs/{r['id']}/hint",json={'step_id':r['step']['id']}).status_code==404


def test_hint_charged_once(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    path=f"/api/runs/{r['id']}/hint"
    for _ in range(3):
        result=p.post(path,json={'step_id':r['step']['id']}).json()
        assert result['hints']==1
    assert answer(p,r,'8').json()['run']['score']==80


def test_no_hint_does_not_charge(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    for val in ['8','елка']:r=answer(p,r,val).json()['run']
    assert p.post(f"/api/runs/{r['id']}/hint",json={'step_id':r['step']['id']}).status_code==404
    assert p.get(f"/api/runs/{r['id']}").json()['hints']==0


def test_repeated_answer_cannot_skip_next_step(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    assert answer(p,r,'8').status_code==200
    assert answer(p,r,'8').status_code==409
    assert p.get(f"/api/runs/{r['id']}").json()['current']==1


def test_parallel_submission_advances_once(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses=list(pool.map(lambda _:answer(p,r,'8'),range(2)))
    assert sorted(x.status_code for x in responses)==[200,409]
    assert p.get(f"/api/runs/{r['id']}").json()['current']==1
    with app.state.factory() as db:
        assert len(list(db.scalars(select(Attempt))))==1


def test_resume_after_logout_and_new_app_instance(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    answer(p,r,'8');p.post('/api/auth/logout')
    other=create_app(app.state.engine.url.render_as_string(hide_password=False),seed_demo=False)
    with TestClient(other) as fresh:
        assert fresh.post('/api/auth/login',json={'email':'player@test.local','password':PASSWORD}).status_code==200
        assert fresh.get('/api/runs').json()[0]['current']==1
        assert join(fresh,q)['id']==r['id']


def test_draft_is_invisible_and_cannot_be_joined(client,app):
    q=setup_quest(client,publish=False);p=player(app)
    assert p.get('/api/quests').json()==[]
    assert p.post('/api/runs/join',json={'code':q['code']}).status_code==404


def test_published_quest_frozen_and_copy_editable(client):
    q=setup_quest(client);root=f"/api/author/quests/{q['id']}"
    assert client.put(root,json=BODY).status_code==409
    assert client.delete(root).status_code==409
    copy=client.post(root+'/copy').json()
    assert copy['id']!=q['id'] and copy['code']!=q['code'] and not copy['published']
    assert client.put(f"/api/author/quests/{copy['id']}",json=BODY).status_code==200


def test_archive_blocks_new_joins_but_preserves_active_progress(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    assert client.post(f"/api/author/quests/{q['id']}/archive").json()['archived']
    assert client.get('/api/quests').json()==[]
    assert p.post('/api/runs/join',json={'code':q['code']}).status_code==404
    assert answer(p,r,'8').status_code==200
    assert not client.post(f"/api/author/quests/{q['id']}/archive").json()['archived']


def test_duplicate_registration_and_wrong_password(client):
    register(client)
    assert client.post('/api/auth/register',json={'email':'AUTHOR@test.local','name':'Другой','password':PASSWORD}).status_code==409
    assert client.post('/api/auth/login',json={'email':'author@test.local','password':'wrong-password'}).status_code==401
    assert client.post('/api/auth/login',json={'email':'unknown@test.local','password':PASSWORD}).status_code==401


def test_hashes_and_http_only_session(client,app):
    register(client)
    with app.state.factory() as db:
        user=db.scalar(select(User));session=db.scalar(select(Session))
        assert user.password_hash.startswith('scrypt$') and PASSWORD not in user.password_hash
        assert session.token_hash!=client.cookies.get('questlab_session')
    response=client.post('/api/auth/login',json={'email':'author@test.local','password':PASSWORD})
    assert 'HttpOnly' in response.headers['set-cookie'] and 'SameSite=lax' in response.headers['set-cookie']


def test_expired_and_revoked_session(client,app):
    register(client)
    with app.state.factory() as db:
        for session in db.scalars(select(Session)):session.expires_at=int(time.time())-1
        db.commit()
    assert client.get('/api/auth/me').status_code==401
    client.post('/api/auth/login',json={'email':'author@test.local','password':PASSWORD})
    old=client.cookies.get('questlab_session');client.post('/api/auth/logout')
    client.cookies.set('questlab_session',old)
    assert client.get('/api/auth/me').status_code==401


def test_csrf_origin_and_anonymous_writes(client):
    assert client.post('/api/auth/logout',headers={'Origin':'https://evil.example'}).status_code==403
    assert client.post('/api/author/quests',json=BODY).status_code==401
    assert client.get('/api/author/quests').status_code==401


@pytest.mark.parametrize('changes',[{'steps':[]},{'minutes':0},{'category':'неизвестно'},
                                   {'title':'  '},{'steps':[{'title':'Этап','question':'Вопрос?','answer':'   '}]}])
def test_invalid_quest_is_rejected(client,changes):
    register(client)
    assert client.post('/api/author/quests',json=BODY|changes).status_code==422


def test_draft_edit_replaces_order_and_delete_removes_steps(client):
    q=setup_quest(client,publish=False)
    changed=BODY|{'steps':list(reversed(BODY['steps']))}
    root=f"/api/author/quests/{q['id']}"
    assert client.put(root,json=changed).status_code==200
    assert client.get(root).json()['steps'][0]['title']=='Третий этап'
    assert client.delete(root).status_code==204
    assert client.get(root).status_code==404


def test_csv_formula_is_escaped_and_not_public(client,app):
    q=setup_quest(client);p=player(app,name='=SUM(1,2)');join(p,q)
    path=f"/api/author/quests/{q['id']}/results.csv"
    assert p.get(path).status_code==404
    response=client.get(path)
    assert "'=SUM(1,2)" in response.text and response.content.startswith(b'\xef\xbb\xbf')


def test_answer_normalization():
    assert normalize_answer('  ЁЛКА  В  ЛЕСУ ')==normalize_answer('елка в лесу')
    assert normalize_answer('ＨＴＴＰ')=='http'
    assert normalize_answer('ответ!')!=normalize_answer('ответ')


def test_finished_run_rejects_more_answers_and_score_floor(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    for _ in range(12):r=answer(p,r,'0').json()['run']
    assert r['score']==0
    for val in ['8','елка','5']:r=answer(p,r,val).json()['run']
    assert r['score']==180
    assert answer(p,r,'5',BODY['minutes']).status_code==409


def test_health_and_security_headers(client):
    r=client.get('/api/health')
    assert r.status_code==200 and r.json()['status']=='ok'
    assert r.headers['X-Content-Type-Options']=='nosniff'
    assert 'no-store' in r.headers['Cache-Control']
    assert "script-src 'self'" in r.headers['Content-Security-Policy']


def test_auth_rate_limit(client):
    for i in range(20):
        assert client.post('/api/auth/login',json={'email':'none@test.local','password':PASSWORD}).status_code==401
    assert client.post('/api/auth/login',json={'email':'none@test.local','password':PASSWORD}).status_code==429
