import json
import asyncio
import time
import uuid
import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, inspect, text
from app.database import Quest, Step, User, Run, AIGeneration
from app.main import create_app
from app.migrations import upgrade_schema
from app.seed import seed
from app.stories import STORIES
from app.llm import GigaChatClient, parse_json_reply, LLMError
from test_workflow import app, client, register, player, setup_quest, join, answer, BODY, PASSWORD


@pytest.mark.parametrize('story',STORIES,ids=[s['code'] for s in STORIES])
def test_complete_story_and_unlocking(client,app,story):
    seed(app.state.factory)
    p=player(app)
    run=join(p,{'code':story['code']})
    assert run['journal']==[] and 'epilogue' not in run
    assert story['epilogue'] not in json.dumps(p.get('/api/quests').json(),ensure_ascii=False)
    for i,stage in enumerate(story['steps']):
        assert run['step']['question']==stage['question']
        assert stage['reveal'] not in json.dumps(run,ensure_ascii=False)
        result=answer(p,run,stage['answer']).json()
        assert result['correct'] and result['revelation']==stage['reveal']
        run=result['run'];assert len(run['journal'])==i+1
        if i<len(story['steps'])-1:assert 'epilogue' not in run
    assert run['finished'] and run['epilogue']==story['epilogue'] and run['score']==600


def test_independent_puzzle_constraints():
    train=[p for p in (2,5,7) if sum((p==2,p!=5,p!=2))==1]
    lockers=[str(n) for n in (214,241,412,421) if str(n)[0]!='4' and str(n)[1]!='1']
    candidates=[]
    for thief in ['ира','марк','лев']:
        if sum((thief!='ира',thief=='ира',thief!='марк'))==1:candidates.append(thief)
    assert train==[5] and lockers==['241'] and candidates==['марк']
    assert int('101101',2)^int('001110',2)==35
    assert (8-17)%(24*60)==23*60+51


def test_additive_migration_keeps_legacy_data(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q);answer(p,r,'8')
    with app.state.engine.begin() as conn:
        for table,column in [('quests','prologue'),('quests','epilogue'),('steps','reveal')]:
            conn.execute(text(f'ALTER TABLE {table} DROP COLUMN {column}'))
    upgrade_schema(app.state.engine);upgrade_schema(app.state.engine)
    assert {'prologue','epilogue'} <= {c['name'] for c in inspect(app.state.engine).get_columns('quests')}
    assert p.get(f"/api/runs/{r['id']}").json()['current']==1


def test_seed_archives_only_original_examples_and_preserves_run(client,app):
    seed(app.state.factory)
    with app.state.factory() as db:
        owner=db.scalar(select(User).where(User.email=='author@questlab.local'))
        old=Quest(owner_id=owner.id,title='Сигнал из обсерватории',code='SIGNAL',
                  description='Исходная демоверсия',category='Логика',minutes=10,published=True)
        db.add(old);db.flush();db.add(Step(quest_id=old.id,position=0,title='Этап',question='Вопрос?',answer='1'))
        custom=Quest(owner_id=owner.id,title='Мой новый сюжет',code='CUSTOM',description='Авторская версия',category='Логика',minutes=10,published=True)
        db.add(custom);db.commit();old_id=old.id
    p=player(app);r=join(p,{'code':'SIGNAL'})
    seed(app.state.factory);seed(app.state.factory)
    with app.state.factory() as db:
        assert db.get(Quest,old_id).archived
        assert not db.scalar(select(Quest).where(Quest.code=='CUSTOM')).archived
        assert len(list(db.scalars(select(Quest).where(Quest.code=='NIGHT731'))))==1
    assert p.get(f"/api/runs/{r['id']}").status_code==200


def mock_provider(app,replies):
    seen=[]
    def handle(request):
        seen.append((request.url.path,request))
        if request.url.path.endswith('/oauth'):
            assert uuid.UUID(request.headers['RqUID']).version==4
            assert request.headers['Authorization'].startswith('Basic ')
            return httpx.Response(200,json={'access_token':'test-token-only','expires_at':int((time.time()+1800)*1000)})
        if request.url.path.endswith('/models'):
            return httpx.Response(200,json={'data':[{'id':'GigaChat'}]})
        value=replies.pop(0)
        return httpx.Response(200,json={'model':'GigaChat','choices':[{'message':{'content':value}}],
                                       'usage':{'prompt_tokens':200,'completion_tokens':100}})
    transport=httpx.MockTransport(handle)
    app.state.ai_client_factory=lambda secret,scope=None:GigaChatClient(secret,scope,transport=transport)
    return seen


def connect(client):
    r=client.post('/api/ai/connection',json={'authorization_key':'fixture-key-that-is-not-a-real-secret','scope':'GIGACHAT_API_PERS'})
    assert r.status_code==200,r.text


def test_ai_create_refine_history_and_manual_publish(client,app):
    register(client)
    draft=BODY|{'prologue':'Завязка расследования','epilogue':'Разгадка тайны','category':'логика'}
    seen=mock_provider(app,['Вот черновик:\n```json\n'+json.dumps(draft)+'\n```\nПроверьте решения.',json.dumps(draft|{'title':'Уточнённая история'})])
    connect(client)
    body={'theme':'История о запертой комнате','step_count':3,'genre':'Детектив','instruction':'Свяжи улики'}
    r=client.post('/api/ai/draft',json=body)
    assert r.status_code==200,r.text
    assert r.json()['review_required'] and r.json()['generation']['source']=='gigachat'
    assert r.json()['draft']['category']=='Логика'
    assert client.get('/api/author/quests').json()==[]
    result=client.post('/api/ai/draft',json=body|{'draft':r.json()['draft'],'instruction':'Измени название'})
    assert result.status_code==200 and result.json()['draft']['title']=='Уточнённая история'
    history=client.get('/api/ai/history').json()
    assert len(history)==2 and history[0]['kind']=='refine'
    assert history[0]['input_tokens']==200 and history[0]['output_tokens']==100
    assert 'fixture-key' not in json.dumps(history)
    assert sum(path.endswith('/oauth') for path,_ in seen)==1
    request=json.loads(next(req.content for path,req in seen if path.endswith('/chat/completions')))
    assert request['response_format']['type']=='json_schema'
    assert request['response_format']['strict'] is True
    assert request['response_format']['schema']['properties']['steps']['minItems']==3
    assert request['response_format']['schema']['properties']['steps']['maxItems']==3
    assert '$ref' not in json.dumps(request['response_format']['schema'])
    assert request['response_format']['schema']['properties']['title']=={'type':'string'}
    saved=client.post('/api/author/quests',json=result.json()['draft']).json()
    assert not saved['published'] and client.get('/api/quests').json()==[]


def test_ai_invalid_json_does_not_replace_or_publish(client,app):
    register(client);mock_provider(app,['not JSON']);connect(client)
    r=client.post('/api/ai/draft',json={'theme':'Сюжет с ложной уликой','step_count':3})
    assert r.status_code==503
    assert client.get('/api/author/quests').json()==[]
    history=client.get('/api/ai/history').json()
    assert history[0]['kind']=='invalid' and history[0]['result']['text']=='not JSON'
    assert history[0]['input_tokens']==200 and history[0]['output_tokens']==100
    assert 'fixture-key' not in json.dumps(history)


def test_json_reply_rejects_ambiguous_or_malformed_blocks():
    for reply in ['```json\n{}\n```\n```json\n{}\n```','```json\n{"title":\n```']:
        with pytest.raises(LLMError):parse_json_reply(reply)


def test_simpler_provider_schema_keeps_server_validation(client,app):
    register(client)
    oversized=BODY|{'steps':[BODY['steps'][0]|{'answer':'x'*201}]*3}
    mock_provider(app,[json.dumps(oversized)]);connect(client)
    response=client.post('/api/ai/draft',json={'theme':'Проверка ограничений ответа модели','step_count':3})
    assert response.status_code==502
    assert client.get('/api/author/quests').json()==[]
    history=client.get('/api/ai/history').json()
    assert history[0]['result']['status']=='invalid_schema'


def test_gigachat_completion_deadline_cancels_without_retry(monkeypatch):
    import app.llm as llm
    monkeypatch.setattr(llm,'COMPLETION_TIMEOUT_SECONDS',0.02)
    calls=[]
    async def slow_response(request):
        calls.append(request.url.path)
        await asyncio.sleep(10)
        return httpx.Response(200,json={})
    provider=GigaChatClient('fixture-key-not-real',transport=httpx.MockTransport(slow_response))
    provider._token='fixture-token';provider._expires=time.time()+1800
    try:
        with pytest.raises(LLMError,match='3 минуты'):provider.complete('system','user')
        assert calls==['/v1/chat/completions']
    finally:provider.close()


def test_credentials_are_scoped_to_session_even_for_same_account(client,app):
    register(client);mock_provider(app,[]);connect(client)
    other=TestClient(app)
    other.post('/api/auth/login',json={'email':'author@test.local','password':PASSWORD})
    assert not other.get('/api/ai/status').json()['connected']
    assert client.get('/api/ai/status').json()['connected']
    assert client.post('/api/auth/logout').status_code==204
    client.post('/api/auth/login',json={'email':'author@test.local','password':PASSWORD})
    assert not client.get('/api/ai/status').json()['connected']


def test_ai_hint_excludes_answer_future_and_epilogue(client,app):
    q=setup_quest(client);p=player(app);run=join(p,q)
    seen=mock_provider(app,['Начните с отношения между соседними числами.'])
    connect(p)
    result=p.post(f"/api/runs/{run['id']}/ai-hint",json={'step_id':run['step']['id']})
    assert result.status_code==200,result.text
    assert result.json()['run']['hints']==1
    sent=json.loads([req for path,req in seen if path.endswith('/chat/completions')][0].content)
    user=json.loads(sent['messages'][1]['content'])
    assert 'answer' not in user and 'epilogue' not in user and 'хвойное' not in json.dumps(user,ensure_ascii=False)
    assert user['unlocked_clues']==[]


def test_ai_unconfigured_is_explicit_error_and_no_hint_penalty(client,app):
    q=setup_quest(client);p=player(app);r=join(p,q)
    response=p.post(f"/api/runs/{r['id']}/ai-hint",json={'step_id':r['step']['id']})
    assert response.status_code==503
    assert p.get(f"/api/runs/{r['id']}").json()['hints']==0


def test_story_fields_saved_copied_and_spoilers_not_public(client):
    register(client)
    body=BODY|{'prologue':'OPENING','epilogue':'SECRET_ENDING','steps':[BODY['steps'][0]|{'reveal':'SECRET_REVEAL'}]}
    q=client.post('/api/author/quests',json=body).json()
    client.post(f"/api/author/quests/{q['id']}/publish")
    public=json.dumps(client.get('/api/quests').json())
    assert 'SECRET_ENDING' not in public and 'SECRET_REVEAL' not in public
    copied=client.post(f"/api/author/quests/{q['id']}/copy").json()
    editor=client.get(f"/api/author/quests/{copied['id']}").json()
    assert editor['epilogue']=='SECRET_ENDING' and editor['steps'][0]['reveal']=='SECRET_REVEAL'
