# Локальная проверка Windows и GitHub — 10 декабря 2026 года

После живой ошибки JSON установлен response_format json_schema и добавлена проверка разметки ответа. Окончательный прогон после общего таймаута: **41 passed на SQLite (16.46 s) и 41 passed на PostgreSQL (18.37 s)**. Журналы: evidence/pytest-windows-sqlite-final.xml и evidence/pytest-windows-postgresql-final.xml. CI исправления успешен: https://github.com/uliannnna/questlab/actions/runs/48567296301; журналы evidence/github-ci-final-code.json и .txt.

Живой OAuth/models подтверждён HTTP 200 и пользователем. Первая генерация отклонена как некорректный JSON; её сырой ответ и usage до исправления не сохранялись. Повторная попытка затянулась, в истории успешного ответа нет. Введён общий предел 180 секунд с отменой запросов без автоматического повтора; регрессия подтверждает один вызов и освобождение ожидания. Генерация, уточнение и наводка пока не подтверждены. Ключ не читался и не сохранялся.

| Проверка | Реальный результат | Свидетельство |
|---|---|---|
| Docker Desktop / Compose | Engine 29.4.3, Compose v5.1.3; app/db healthy | evidence/docker-windows-start.txt |
| HTTP health | status=ok, version=1.1.0, database=postgresql | evidence/health-windows-postgresql.json |
| PostgreSQL 17 | 39 passed, 1 warning, 15.36 s; отдельная questlab_test | evidence/pytest-windows-postgresql.xml и .txt |
| SQLite Windows / Python 3.14 | 39 passed, 1 warning, 15.69 s; отдельное .venv | evidence/pytest-windows-sqlite.xml и .txt |
| Перезапуск app | Сохранены этап 1, 100 баллов и журнал; итог 300/300, результат виден автору | evidence/docker-persistence-smoke.json |
| GitHub | https://github.com/uliannnna/questlab, private | Проверено GitHub CLI |
| GitHub CI | Успех: SQLite, PostgreSQL, JS, Docker build и container smoke | evidence/github-ci-success.json и .txt |
| UI на Windows | Не завершён: средство управления не смогло захватить окно Edge | Не подменяется API-проверкой |
| Живой GigaChat | Пока не подтверждён; ключ вводит пользователь в приложении | MockTransport не считается live |

CI: https://github.com/uliannnna/questlab/actions/runs/48561126982.

Рабочий адрес контейнерной версии: http://127.0.0.1:8001. Порт 8000 уже занят прежним экземпляром на SQLite; его процесс и данные сохранены. Для повторного Compose-запуска на Windows задайте `$env:APP_PORT='8001'`. `.env` создан без перезаписи; пароль случайный URL-safe и не выведен. Тома не удалялись. Ключи и cookie не включены в Git. Полный цикл новой проверки выполнен через реальный HTTP API, исторический браузерный сценарий ниже относится к предыдущей среде.

## Историческая проверка версии 1.1 до локального запуска

### Фактическая проверка версии 1.1

Дата: 9 декабря 2026 года. Результаты относятся к локальному приложению.

| Проверка | Результат | Свидетельство |
|---|---|---|
| API, бизнес-правила и ИИ-протокол на SQLite | 39 passed, 2 предупреждения зависимостей, 8.22 с | evidence/pytest-v1.1.xml |
| Три истории | Все 18 этапов пройдены, по 600 баллов без штрафов | test_complete_story_and_unlocking |
| Однозначность части загадок | Независимый перебор платформы/шкафчика/показаний, часы и XOR | test_independent_puzzle_constraints |
| Старые данные | Аддитивная миграция и идемпотентный seed сохранили прогресс | test_additive_migration_keeps_legacy_data |
| GigaChat OAuth/models/generate/refine | HTTP MockTransport, сохранение истории и usage | test_ai_create_refine_history_and_manual_publish |
| Неправильный JSON | Нет квеста и автопубликации | test_ai_invalid_json_does_not_replace_or_publish |
| Ключи и наводки | Разделены по сессиям; будущий контекст исключён; при ошибке нет штрафа | tests/test_story_ai.py |
| Chromium, новая история | NIGHT731, 570/600, 1 ошибка и 1 подсказка; перезагрузка сохраняет журнал | screenshots/ и журнал ниже |
| Узкий экран ИИ | iframe 390 px, полезная ширина 375 px; scrollWidth=clientWidth=375, меню в две строки | наблюдение Chromium версии 1.1 |
| Живой GigaChat | Не подтверждён: ключ не введён; проба без авторизации HTTP 503 | evidence/gigachat-connectivity.txt |
| PostgreSQL API и Docker | Не выполнялись; Docker Engine отсутствует | конфигурация подготовлена |
| CI | Workflow создан, удалённый запуск не выполнялся | .github/workflows/ci.yml |
| JavaScript/Python | Синтаксис проверен; тесты импортируют текущие модули | app/static/app.js, story-art.js, compileall |

## Браузерный сценарий версии 1.1

1. Открыт каталог с NIGHT731, HELIOS, LOT13 и новыми SVG-обложками.
2. Начат NIGHT731, показаны завязка и первый документ.
3. Ответ «2» дал одну ошибку; обычная подсказка списала 20 баллов один раз.
4. Ответ «5» открыл первую сцену; показано 70 баллов.
5. На следующем этапе виден журнал первой улики. После обновления прогресс сохранён.
6. Ответы «241», «кира», «23:51», «вера», «5251» завершили историю.
7. Отдельно проверены промежуточные сцены открытия и кнопка чтения развязки.
8. Итог: 570/600, одна ошибка и одна подсказка, свой эпилог «Поезда».
9. Открыт «ИИ-соавтор»: поле ключа закрытое, scope PERS, тема, уточнения и история.
   Успешная живая генерация не выполнялась и не изображена на скриншотах.

## Разделение текущих и исторических свидетельств

`pytest-sqlite.xml`, `postgresql-schema.txt`, `config-check.txt`,
`api-example.json`, `smoke-timing.json` и `verification-v1.0.md` относятся к 1.0.
Старый DDL-прогон проверял шесть таблиц в автономном PostgreSQL 16.2; это не полный
API-тест и не подтверждение новой семитабличной версии. Текущий `schema.sql` заново
сгенерирован из моделей для диалекта PostgreSQL, но не исполнялся на сервере.
Старые screenshot editor-final/results/mobile относятся к 1.0. Новые catalog/play/
reveal/finish/ai сняты с 1.1. Физические телефоны и нагрузка не проверялись.

Скриншоты содержат только искусственные демоаккаунты. Рабочая БД, cookie, .env и
ключи не входят в архив. Mock-usage 200/100 — тестовая фикстура, не расход аккаунта.

## Дополнение: локальный запуск на Windows

Добавлены `start_docker_windows.bat`, `start_docker_windows.ps1` и
`CODEX_LOCAL_TASK.md`. Launcher создаёт .env только при отсутствии, запускает
Docker Desktop, app/PostgreSQL и проверяет database=postgresql перед открытием UI.
Создаваемый после реального успеха `local-docker-start.json` подтверждает только
startup/health, а не весь набор тестов. В среде подготовки Windows/PowerShell и
Docker Engine отсутствуют; launcher на Windows не выполнялся. Приложение на
компьютере пользователя и GitHub-репозиторий пока не созданы.
Титульный лист обновлён по подтверждённым данным: РЭУ им. Г. В. Плеханова,
Самойлова Юлия, группа 15.27Д-ИСТ03/25б.

## Дополнительная живая проверка ключа из .env — 10.12.2026

Архив запущен отдельно на 127.0.0.1:8010. OAuth/models успешны. Устаревший alias GigaChat заменён доступной GigaChat-2. Сложная схема вызывала таймаут; для провайдера схема развёрнута без $ref и ограничений длины, полная проверка QuestInput сохранена. Категории ограничены enum и нормализуются по регистру. Реальная генерация через API: HTTP 200 за 2.18 s, 3 этапа, модель GigaChat-2:2.0.30.01, usage 284/322. Фактический результат: evidence/gigachat-env-live-success.json. Уточнение и наводка в дополнительном прогоне не вызывались. Набор расширен до 42 тестов; SQLite 42 passed. Старые отчёты отражают предыдущую проверку.
