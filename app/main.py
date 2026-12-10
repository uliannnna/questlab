"""QuestLab HTTP API. Run: python -m uvicorn app.main:app --port 8000."""
import csv
import json
import io
import os
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func, delete, update, text
from sqlalchemy.exc import IntegrityError

from .database import Base, User, Session, Quest, Step, Run, Attempt, AIGeneration, make_database
from .schemas import (Registration, Credentials, QuestInput, JoinInput, AnswerInput, HintInput,
                      AIDraftInput, AIHintInput, AIConnectionInput, quest_generation_schema)
from .security import hash_password, verify_password, normalize_answer, token_digest
from .llm import GigaChatClient, LLMError, parse_json_reply, AUTHOR_SYSTEM, HINT_SYSTEM
from .telemetry import Metrics
from pydantic import ValidationError

STATIC = Path(__file__).parent / 'static'
COOKIE = 'questlab_session'


def create_app(database_url=None, seed_demo=None):
    database_url = database_url or os.getenv('DATABASE_URL', 'sqlite:///./questlab.db')
    engine, factory = make_database(database_url)
    demo = os.getenv('SEED_DEMO', 'false').lower() == 'true' if seed_demo is None else seed_demo
    secure_cookie = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
    counters = defaultdict(deque)
    limiter_lock = threading.Lock()
    dummy_password = hash_password(secrets.token_urlsafe(24))
    ai_clients = {}
    ai_locks = defaultdict(threading.Lock)
    ai_quotas = defaultdict(deque)

    @asynccontextmanager
    async def lifespan(app):
        from .migrations import upgrade_schema
        upgrade_schema(engine)
        if demo:
            from .seed import seed
            seed(factory)
        yield
        for client in ai_clients.values():
            client.close()
        engine.dispose()

    app = FastAPI(title='КвестЛаб', version='1.1.0', lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url='/api/openapi.json')
    app.state.engine = engine
    app.state.factory = factory
    app.state.ai_client_factory = GigaChatClient

    @app.middleware('http')
    async def safeguards(request, call_next):
        if request.method in {'POST', 'PUT', 'DELETE', 'PATCH'}:
            origin = request.headers.get('origin')
            if origin and urlsplit(origin).netloc != request.headers.get('host'):
                return JSONResponse({'detail': 'Запрос с другого сайта запрещён'}, status_code=403)
            length = request.headers.get('content-length', '0')
            if length.isdigit() and int(length) > 250_000:
                return JSONResponse({'detail': 'Слишком большой запрос'}, status_code=413)
            now = time.monotonic()
            auth = request.url.path in {'/api/auth/login', '/api/auth/register'}
            key = (request.client.host if request.client else 'unknown', auth)
            with limiter_lock:
                if len(counters) > 5000:
                    for old_key in list(counters):
                        if not counters[old_key] or counters[old_key][-1] <= now - 60:
                            del counters[old_key]
                bucket = counters[key]
                while bucket and bucket[0] <= now - 60:
                    bucket.popleft()
                if len(bucket) >= (20 if auth else 180):
                    return JSONResponse({'detail': 'Слишком много запросов. Подождите минуту.'},
                                        status_code=429, headers={'Retry-After': '60'})
                bucket.append(now)
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'self'; "
            "base-uri 'self'; form-action 'self'; object-src 'none'")
        if request.url.path.startswith('/api'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    metrics = Metrics()

    @app.middleware('http')
    async def record_metrics(request, call_next):
        started = time.monotonic()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            if request.url.path != '/metrics':
                metrics.observe(status, time.monotonic() - started)

    @app.get('/metrics', include_in_schema=False)
    def prometheus_metrics():
        return Response(metrics.render(), media_type='text/plain; version=0.0.4',
                        headers={'Cache-Control': 'no-store'})

    def get_db():
        with factory() as db:
            yield db

    def current_user(request, db):
        token = request.cookies.get(COOKIE)
        session = db.get(Session, token_digest(token)) if token else None
        if not session or session.expires_at <= int(time.time()):
            raise HTTPException(401, 'Войдите в аккаунт')
        user = db.get(User, session.user_id)
        if not user:
            raise HTTPException(401, 'Сессия недействительна')
        return user

    def user_data(user):
        return {'id': user.id, 'name': user.name, 'email': user.email}

    def start_session(user, db, response):
        token = secrets.token_urlsafe(32)
        db.execute(delete(Session).where(Session.expires_at < int(time.time())))
        db.add(Session(token_hash=token_digest(token), user_id=user.id,
                       expires_at=int(time.time()) + 604800))
        db.commit()
        response.set_cookie(COOKIE, token, max_age=604800, httponly=True,
                            secure=secure_cookie, samesite='lax', path='/')
        return user_data(user)

    def owned_quest(quest_id, user, db, editable=False):
        quest = db.get(Quest, quest_id)
        if not quest or quest.owner_id != user.id:
            raise HTTPException(404, 'Квест не найден')
        if editable and quest.published:
            raise HTTPException(409, 'Опубликованный квест неизменяем. Создайте копию.')
        return quest

    def quest_steps(quest_id, db):
        return list(db.scalars(select(Step).where(Step.quest_id == quest_id).order_by(Step.position)))

    def quest_summary(quest, db):
        return {'id': quest.id, 'title': quest.title, 'description': quest.description,
                'category': quest.category, 'minutes': quest.minutes,
                'published': quest.published, 'archived': quest.archived, 'code': quest.code,
                'step_count': db.scalar(select(func.count()).select_from(Step).where(Step.quest_id == quest.id)),
                'players': db.scalar(select(func.count()).select_from(Run).where(Run.quest_id == quest.id)),
                'author': db.get(User, quest.owner_id).name}

    def get_run(run_id, user, db):
        run = db.get(Run, run_id)
        if not run or run.user_id != user.id:
            raise HTTPException(404, 'Прохождение не найдено')
        return run

    def run_data(run, db):
        quest = db.get(Quest, run.quest_id)
        steps = quest_steps(quest.id, db)
        result = {'id': run.id, 'quest_id': quest.id, 'title': quest.title,
                  'prologue': quest.prologue,
                  'category': quest.category, 'current': run.current, 'total': len(steps),
                  'mistakes': run.mistakes, 'hints': len(run.hinted_steps),
                  'score': max(0, run.current * 100 - run.mistakes * 10 - len(run.hinted_steps) * 20),
                  'finished': run.finished_at is not None, 'started_at': run.started_at,
                  'finished_at': run.finished_at,
                  'outline': [{'title': step.title, 'done': i < run.current,
                               'active': i == run.current} for i, step in enumerate(steps)],
                  'journal': [{'title': s.title, 'text': s.reveal} for s in steps[:run.current] if s.reveal]}
        if run.finished_at is not None:
            result['epilogue'] = quest.epilogue
        if run.current < len(steps):
            step = steps[run.current]
            used = step.id in run.hinted_steps
            result['step'] = {'id': step.id, 'title': step.title, 'question': step.question,
                              'has_hint': bool(step.hint), 'hint_used': used,
                              'hint': step.hint if used else None}
            if used:
                previous = db.scalars(select(AIGeneration).where(AIGeneration.user_id == run.user_id,
                                     AIGeneration.kind == 'hint').order_by(AIGeneration.id.desc()).limit(100))
                for generated in previous:
                    if generated.result.get('run_id') == run.id and generated.result.get('step_id') == step.id:
                        result['step']['ai_hint'] = generated.result.get('text')
                        break
        else:
            result['step'] = None
        return result

    def active_step(run, step_id, db):
        steps = quest_steps(run.quest_id, db)
        if run.finished_at is not None or run.current >= len(steps):
            raise HTTPException(409, 'Квест уже завершён')
        step = steps[run.current]
        if step.id != step_id:
            raise HTTPException(409, 'Задание изменилось. Обновите прохождение.')
        return step, steps

    def mutate_run(run, db, **values):
        """Compare-and-swap prevents a double submit from advancing two steps."""
        changed = db.execute(update(Run).where(Run.id == run.id, Run.version == run.version)
                             .values(**values, version=run.version + 1)
                             .execution_options(synchronize_session=False))
        if changed.rowcount != 1:
            db.rollback()
            raise HTTPException(409, 'Прохождение обновлено в другом окне. Обновите страницу.')

    @app.get('/api/health')
    def health(db=Depends(get_db)):
        db.execute(text('SELECT 1'))
        return {'status': 'ok', 'version': '1.1.0', 'database': engine.dialect.name}

    @app.get('/api/config')
    def config():
        return {'demo': demo}

    def ai_key(request):
        token = request.cookies.get(COOKIE)
        return token_digest(token) if token else ''

    def ai_client(request):
        key = ai_key(request)
        if key in ai_clients:
            return ai_clients[key]
        credential = os.getenv('GIGACHAT_CREDENTIALS', '').strip()
        if credential:
            client = app.state.ai_client_factory(credential)
            ai_clients[key] = client
            return client
        raise HTTPException(503, 'GigaChat ещё не подключён. Откройте настройки ИИ и введите ключ авторизации.')

    @app.get('/api/ai/status')
    def ai_status(request: Request, db=Depends(get_db)):
        current_user(request, db)
        client = ai_clients.get(ai_key(request))
        return {'provider': 'GigaChat', 'connected': bool(client or os.getenv('GIGACHAT_CREDENTIALS')),
                'model': client.model if client else os.getenv('GIGACHAT_MODEL', 'GigaChat-2'),
                'credentials_storage': 'session-memory'}

    @app.post('/api/ai/connection')
    def connect_ai(data: AIConnectionInput, request: Request, db=Depends(get_db)):
        current_user(request, db)
        secret = data.authorization_key.get_secret_value().strip()
        if not 16 <= len(secret) <= 4096 or any(c in secret for c in '\r\n'):
            raise HTTPException(422, 'Проверьте формат ключа авторизации GigaChat.')
        try:
            client = app.state.ai_client_factory(secret, scope=data.scope)
            models = client.models()
            if models and client.model not in models:
                client.model = next((name for name in models if not any(x in name.lower() for x in ['max','pro','ultra'])), models[0])
        except (LLMError, OSError) as error:
            if 'client' in locals():client.close()
            raise HTTPException(503, str(error) if isinstance(error, LLMError) else 'Не удалось загрузить сертификат GigaChat.')
        old = ai_clients.pop(ai_key(request), None)
        if old:old.close()
        ai_clients[ai_key(request)] = client
        return {'connected': True, 'provider': 'GigaChat', 'model': client.model,
                'available_models': models, 'credentials_storage': 'session-memory'}

    @app.delete('/api/ai/connection', status_code=204)
    def disconnect_ai(request: Request, db=Depends(get_db)):
        current_user(request, db)
        client = ai_clients.pop(ai_key(request), None)
        if client:client.close()

    def reserve_ai(user_id):
        lock = ai_locks[user_id]
        if not lock.acquire(blocking=False):
            raise HTTPException(409, 'Дождитесь завершения предыдущего ИИ-запроса.')
        now = time.monotonic()
        calls = ai_quotas[user_id]
        while calls and calls[0] <= now - 900:calls.popleft()
        if len(calls) >= 8:
            lock.release()
            raise HTTPException(429, 'Доступно до 8 ИИ-запросов за 15 минут на аккаунт.')
        calls.append(now)
        return lock

    def save_generation(user, kind, prompt, output, payload, db):
        generation = AIGeneration(user_id=user.id, kind=kind, model=output.model, prompt=prompt,
                                  result=payload, input_tokens=output.input_tokens,
                                  output_tokens=output.output_tokens, duration_ms=output.duration_ms)
        db.add(generation)
        db.commit()
        return {'id': generation.id, 'model': output.model, 'input_tokens': output.input_tokens,
                'output_tokens': output.output_tokens, 'duration_ms': output.duration_ms,
                'source': 'gigachat'}

    @app.post('/api/ai/draft')
    def generate_draft(data: AIDraftInput, request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        client = ai_client(request)
        lock = reserve_ai(user.id)
        schema = quest_generation_schema(data.step_count)
        prompt = json.dumps({'theme': data.theme, 'genre': data.genre, 'step_count': data.step_count,
                              'instruction': data.instruction,
                              'previous_draft': data.draft.model_dump() if data.draft else None,
                              'required_output_schema': schema}, ensure_ascii=False)
        try:
            output = client.complete(AUTHOR_SYSTEM, prompt, response_schema=schema)
            parsed = parse_json_reply(output.text)
            generated = QuestInput.model_validate(parsed)
            if len(generated.steps) != data.step_count:
                raise LLMError('ИИ вернул другое число этапов. Черновик не перезаписан; повторите с уточнением.')
            payload = generated.model_dump()
            meta = save_generation(user, 'refine' if data.draft else 'draft', prompt, output,
                                   {'draft': payload, 'status': 'valid'}, db)
            return {'draft': payload, 'generation': meta, 'review_required': True}
        except ValidationError:
            if 'output' in locals():
                save_generation(user, 'invalid', prompt, output,
                                {'status': 'invalid_schema', 'text': output.text}, db)
            raise HTTPException(502, 'Ответ GigaChat не соответствует структуре квеста. Черновик не изменён; уточните запрос.')
        except LLMError as error:
            if 'output' in locals():
                save_generation(user, 'invalid', prompt, output,
                                {'status': 'invalid_reply', 'text': output.text}, db)
            raise HTTPException(503, str(error))
        finally:
            lock.release()

    @app.get('/api/ai/history')
    def ai_history(request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        rows = db.scalars(select(AIGeneration).where(AIGeneration.user_id == user.id)
                          .order_by(AIGeneration.id.desc()).limit(100))
        return [{'id': row.id, 'kind': row.kind, 'model': row.model, 'prompt': row.prompt,
                 'result': row.result, 'input_tokens': row.input_tokens, 'output_tokens': row.output_tokens,
                 'duration_ms': row.duration_ms, 'created_at': row.created_at} for row in rows]

    @app.post('/api/auth/register', status_code=201)
    def register(data: Registration, response: Response, db=Depends(get_db)):
        user = User(email=data.email, name=data.name, password_hash=hash_password(data.password))
        db.add(user)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, 'Почта уже зарегистрирована')
        return start_session(user, db, response)

    @app.post('/api/auth/login')
    def login(data: Credentials, response: Response, db=Depends(get_db)):
        user = db.scalar(select(User).where(User.email == data.email))
        if not verify_password(data.password, user.password_hash if user else dummy_password) or not user:
            raise HTTPException(401, 'Неверная почта или пароль')
        return start_session(user, db, response)

    @app.post('/api/auth/logout', status_code=204)
    def logout(request: Request, response: Response, db=Depends(get_db)):
        token = request.cookies.get(COOKIE)
        if token:
            client = ai_clients.pop(token_digest(token), None)
            if client:client.close()
            db.execute(delete(Session).where(Session.token_hash == token_digest(token)))
            db.commit()
        response.delete_cookie(COOKIE, path='/')

    @app.get('/api/auth/me')
    def me(request: Request, db=Depends(get_db)):
        return user_data(current_user(request, db))

    @app.get('/api/quests')
    def catalog(db=Depends(get_db)):
        quests = db.scalars(select(Quest).where(Quest.published.is_(True), Quest.archived.is_(False))
                           .order_by(Quest.created_at.desc(), Quest.id.desc()).limit(200))
        return [quest_summary(q, db) for q in quests]

    @app.get('/api/author/quests')
    def mine(request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        quests = db.scalars(select(Quest).where(Quest.owner_id == user.id).order_by(Quest.id.desc()))
        return [quest_summary(q, db) for q in quests]

    def save_steps(quest, data, db):
        for i, value in enumerate(data.steps):
            db.add(Step(quest_id=quest.id, position=i, title=value.title, question=value.question,
                        answer=normalize_answer(value.answer), hint=value.hint, reveal=value.reveal))

    @app.post('/api/author/quests', status_code=201)
    def create_quest(data: QuestInput, request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        quest = Quest(owner_id=user.id, title=data.title, description=data.description,
                      prologue=data.prologue, epilogue=data.epilogue,
                      category=data.category, minutes=data.minutes, code=secrets.token_hex(4).upper())
        db.add(quest)
        db.flush()
        save_steps(quest, data, db)
        db.commit()
        return quest_summary(quest, db)

    @app.get('/api/author/quests/{quest_id}')
    def editor(quest_id: int, request: Request, db=Depends(get_db)):
        quest = owned_quest(quest_id, current_user(request, db), db)
        result = quest_summary(quest, db)
        result['prologue'], result['epilogue'] = quest.prologue, quest.epilogue
        result['steps'] = [{'title': s.title, 'question': s.question, 'answer': s.answer,
                            'hint': s.hint, 'reveal': s.reveal} for s in quest_steps(quest.id, db)]
        return result

    @app.put('/api/author/quests/{quest_id}')
    def edit_quest(quest_id: int, data: QuestInput, request: Request, db=Depends(get_db)):
        quest = owned_quest(quest_id, current_user(request, db), db, editable=True)
        # Acquire a write lock AND recheck publication atomically: a concurrent
        # publish must never allow a stale draft editor to replace live steps.
        changed = db.execute(update(Quest).where(Quest.id == quest.id, Quest.published.is_(False))
                             .values(title=data.title, description=data.description,
                                     prologue=data.prologue, epilogue=data.epilogue,
                                     category=data.category, minutes=data.minutes)
                             .execution_options(synchronize_session=False))
        if changed.rowcount != 1:
            db.rollback()
            raise HTTPException(409, 'Квест уже опубликован. Создайте копию.')
        db.execute(delete(Step).where(Step.quest_id == quest.id))
        save_steps(quest, data, db)
        db.commit()
        db.refresh(quest)
        return quest_summary(quest, db)

    @app.delete('/api/author/quests/{quest_id}', status_code=204)
    def remove_quest(quest_id: int, request: Request, db=Depends(get_db)):
        quest = owned_quest(quest_id, current_user(request, db), db, editable=True)
        changed = db.execute(delete(Quest).where(Quest.id == quest.id, Quest.published.is_(False))
                             .execution_options(synchronize_session=False))
        if changed.rowcount != 1:
            db.rollback()
            raise HTTPException(409, 'Квест уже опубликован. Удаление недоступно.')
        db.commit()

    @app.post('/api/author/quests/{quest_id}/publish')
    def publish(quest_id: int, request: Request, db=Depends(get_db)):
        quest = owned_quest(quest_id, current_user(request, db), db)
        if not quest_steps(quest.id, db):
            raise HTTPException(422, 'Добавьте хотя бы одно задание')
        quest.published = True
        db.commit()
        return quest_summary(quest, db)

    @app.post('/api/author/quests/{quest_id}/archive')
    def archive(quest_id: int, request: Request, db=Depends(get_db)):
        quest = owned_quest(quest_id, current_user(request, db), db)
        quest.archived = not quest.archived
        db.commit()
        return quest_summary(quest, db)

    @app.post('/api/author/quests/{quest_id}/copy', status_code=201)
    def copy_quest(quest_id: int, request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        source = owned_quest(quest_id, user, db)
        quest = Quest(owner_id=user.id, title=(source.title[:90] + ' — копия'),
                      prologue=source.prologue, epilogue=source.epilogue,
                      description=source.description, category=source.category,
                      minutes=source.minutes, code=secrets.token_hex(4).upper())
        db.add(quest)
        db.flush()
        for s in quest_steps(source.id, db):
            db.add(Step(quest_id=quest.id, position=s.position, title=s.title,
                        question=s.question, answer=s.answer, hint=s.hint, reveal=s.reveal))
        db.commit()
        return quest_summary(quest, db)

    @app.post('/api/runs/join')
    def join(data: JoinInput, request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        quest = db.scalar(select(Quest).where(Quest.code == data.code.upper(),
                          Quest.published.is_(True), Quest.archived.is_(False)))
        if not quest:
            raise HTTPException(404, 'Активный квест с таким кодом не найден')
        run = db.scalar(select(Run).where(Run.user_id == user.id, Run.quest_id == quest.id))
        if not run:
            run = Run(user_id=user.id, quest_id=quest.id)
            db.add(run)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                run = db.scalar(select(Run).where(Run.user_id == user.id, Run.quest_id == quest.id))
        return run_data(run, db)

    @app.get('/api/runs')
    def runs(request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        return [run_data(r, db) for r in db.scalars(select(Run).where(Run.user_id == user.id)
                                                   .order_by(Run.started_at.desc(), Run.id.desc()))]

    @app.get('/api/runs/{run_id}')
    def get_progress(run_id: int, request: Request, db=Depends(get_db)):
        return run_data(get_run(run_id, current_user(request, db), db), db)

    @app.post('/api/runs/{run_id}/answer')
    def answer(run_id: int, data: AnswerInput, request: Request, db=Depends(get_db)):
        run = get_run(run_id, current_user(request, db), db)
        step, steps = active_step(run, data.step_id, db)
        correct = secrets.compare_digest(normalize_answer(data.answer).encode(), step.answer.encode())
        values = {'current': run.current + 1} if correct else {'mistakes': run.mistakes + 1}
        if correct and run.current + 1 == len(steps):
            values['finished_at'] = int(time.time())
        mutate_run(run, db, **values)
        db.add(Attempt(run_id=run.id, step_id=step.id, correct=correct))
        db.commit()
        db.refresh(run)
        return {'correct': correct, 'revelation': step.reveal if correct else None,
                'run': run_data(run, db)}

    @app.post('/api/runs/{run_id}/hint')
    def hint(run_id: int, data: HintInput, request: Request, db=Depends(get_db)):
        run = get_run(run_id, current_user(request, db), db)
        step, _ = active_step(run, data.step_id, db)
        if not step.hint:
            raise HTTPException(404, 'У этого задания нет подсказки')
        if step.id not in run.hinted_steps:
            mutate_run(run, db, hinted_steps=run.hinted_steps + [step.id])
            db.commit()
            db.refresh(run)
        return run_data(run, db)

    @app.post('/api/runs/{run_id}/ai-hint')
    def ai_hint(run_id: int, data: AIHintInput, request: Request, db=Depends(get_db)):
        user = current_user(request, db)
        run = get_run(run_id, user, db)
        step, _ = active_step(run, data.step_id, db)
        client = ai_client(request)
        lock = reserve_ai(user.id)
        prompt = json.dumps({'question': step.question, 'author_guidance': step.hint,
                              'unlocked_clues': run_data(run, db)['journal'],
                              'player_request': data.question}, ensure_ascii=False)
        try:
            output = client.complete(HINT_SYSTEM, prompt, max_tokens=220)
            value = output.text.strip()
            normalized = normalize_answer(value)
            if len(value) > 1600 or (len(step.answer) >= 3 and re.search(r'(?<!\w)' + re.escape(step.answer) + r'(?!\w)', normalized)):
                raise LLMError('ИИ-наводка получилась слишком прямой или длинной. Она не показана; баллы не списаны. Можно открыть авторскую подсказку.')
            db.refresh(run)
            active_step(run, data.step_id, db)
            if step.id not in run.hinted_steps:
                mutate_run(run, db, hinted_steps=run.hinted_steps + [step.id])
            meta = save_generation(user, 'hint', prompt, output,
                                   {'run_id': run.id, 'step_id': step.id, 'text': value}, db)
            db.refresh(run)
            return {'text': value, 'run': run_data(run, db), 'generation': meta}
        except LLMError as error:
            raise HTTPException(503, str(error))
        finally:
            lock.release()

    def results(quest_id, request, db):
        quest = owned_quest(quest_id, current_user(request, db), db)
        total = len(quest_steps(quest.id, db))
        rows = []
        for run in db.scalars(select(Run).where(Run.quest_id == quest.id).order_by(Run.id)):
            rows.append({'name': db.get(User, run.user_id).name, 'current': run.current,
                         'total': total, 'finished': run.finished_at is not None,
                         'score': max(0, run.current * 100 - run.mistakes * 10 - len(run.hinted_steps) * 20),
                         'mistakes': run.mistakes, 'hints': len(run.hinted_steps),
                         'started_at': run.started_at, 'finished_at': run.finished_at})
        return rows

    @app.get('/api/author/quests/{quest_id}/results')
    def statistics(quest_id: int, request: Request, db=Depends(get_db)):
        return results(quest_id, request, db)

    @app.get('/api/author/quests/{quest_id}/results.csv')
    def export(quest_id: int, request: Request, db=Depends(get_db)):
        output = io.StringIO(newline='')
        writer = csv.writer(output, delimiter=';')
        writer.writerow(['Имя', 'Пройдено', 'Всего', 'Завершён', 'Баллы', 'Ошибки', 'Подсказки'])
        for row in results(quest_id, request, db):
            name = row['name']
            if name.lstrip().startswith(('=', '+', '-', '@')):
                name = "'" + name
            writer.writerow([name, row['current'], row['total'], 'Да' if row['finished'] else 'Нет',
                             row['score'], row['mistakes'], row['hints']])
        return Response('\ufeff' + output.getvalue(), media_type='text/csv; charset=utf-8',
                        headers={'Content-Disposition': f'attachment; filename="quest-{quest_id}-results.csv"'})

    app.mount('/static', StaticFiles(directory=STATIC), name='static')

    @app.get('/', include_in_schema=False)
    def index():
        return FileResponse(STATIC / 'index.html', headers={'Cache-Control': 'no-cache'})

    return app


app = create_app()
