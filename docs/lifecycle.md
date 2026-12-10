# Десять этапов разработки: итоговая матрица

Дата: 10 декабря 2026 года. Это учебный MVP, с проверенными ниже границами.

| Этап | Реализация и проверка |
|---|---|
| 1. Идея и анализ | Проблема ручной организации квестов, авторы и игроки, сравнение Actionbound/Genially, гипотеза ценности, ограничения и условная оценка трудозатрат — отчёт, раздел 1. Спрос и выручка не измерялись. |
| 2. Требования и продукт | F01–F18, безопасность, серверная проверка, сохранение прогресса; прототип реализован в работающем UI. NFR нагрузки: 200 чтений, 8 клиентов, 0 ошибок, p95 ≤ 1500 мс на локальном стенде. |
| 3. Архитектура | FastAPI, SQLAlchemy, HTML/CSS/JS; SQLite и PostgreSQL, семь таблиц; diagrams/schema.sql. Один worker/реплика из-за памяти лимитера и ИИ-подключений. |
| 4. Планирование | Декомпозиция по функциям и этапам, итерационный Kanban-подход, критерий готовности, Git, VS Code, pytest и Actions. Шаблон Issue превращает обратную связь в проверяемую задачу. |
| 5. Разработка | Рабочие UI/API, документация; 44 автоматических теста на SQLite и PostgreSQL, включая метрики. История коммитов и 30 воспроизводимых промптов в приложении. |
| 6. QA | Юнит/интеграционные тесты, системный HTTP-сценарий, регрессия, реальная нагрузка и 14 защитных HTTP-проверок. pip-audit: известных CVE не найдено; Bandit: нет medium/high. По сохранённым UI-снимкам выполнен эвристический разбор; исследование на независимой группе пользователей не проводилось. |
| 7. Сборка и CI | На push/PR: тесты двух БД, JS, dependency/source audit, Docker build/smoke, HTTP security/load и развёртывание Kubernetes. Полные результаты — Actions и артефакт lifecycle-verification. |
| 8. Релизы и CD | Публичный teacher-v1.0.0 с ZIP; автоматическая доставка в Actions проверенного Docker-образа, исходников, commit и SHA256. Автодеплой выполняется в изолированный Kubernetes CI; постоянный интернет-сервер не предоставлен. |
| 9. DevOps | Compose app/db, Kubernetes namespace/PVC/Secret/Deployments/Services и probes, non-root app, Prometheus и alert rules. Реальный target up. pg_dump восстановлен в новую БД; числа строк семи таблиц совпали. |
| 10. Эксплуатация | SECURITY.md, еженедельные предложения Dependabot без автослияния, runbook, инструкция обновления/отката, backup/restore, Issue для обратной связи, backlog. Патчи проходят полный CI. |

## Фактические свидетельства

- `evidence/load-local.json`: 200 запросов, 8 клиентов, 0 ошибок; p95 213,36 мс, 85,83 запроса/с. Это небольшой локальный тест, не предел ёмкости системы.
- `evidence/security-http-local.json`: все 14 проверок успешны: права, ответы, cookie, origin, размер запроса, SQL-инъекция и logout.
- `evidence/dependency-audit.json`, `security-bandit.json`: аудит на дату запуска.
- `evidence/pytest-lifecycle-sqlite.xml`, `pytest-lifecycle-postgresql.xml`: 44 теста на каждой БД.
- `evidence/backup-restore.json`: новая восстановленная БД; рабочая БД не перезаписывалась, дамп не публиковался.
- `evidence/prometheus-live.json`: target questlab up, правила загружены. Доставка внешних уведомлений не подключена.
- `evidence/gigachat-env-live-success.json`, `gigachat-live-refine-hint.json`: настоящие генерация, уточнение и ИИ-наводка, HTTP 200 и реальные usage. Ключей в свидетельствах нет.

## Сборка, релиз и откат

На странице успешного Actions скачайте `lifecycle-verification`: внутри `questlab-image.tar.gz`, исходники и `SOURCE_COMMIT.txt`. Проверьте SHA256, затем загрузите образ:

```bash
docker load -i questlab-image.tar.gz
export QUESTLAB_IMAGE=questlab:sha-COMMIT_FROM_SOURCE_COMMIT
docker compose -f compose.yaml -f deploy/release.compose.yaml up -d --no-build --wait
python scripts/monitor.py --url http://127.0.0.1:8000/api/health
```

Перед обновлением сохраните приватный pg_dump и тег предыдущего образа. Для отката задайте предыдущий QUESTLAB_IMAGE и повторите up --no-build --wait. Схема должна быть совместимой; несовместимые миграции требуют отдельного плана восстановления. Путь назад подтверждается отсутствием удаления томов, а не обещанием отката любой будущей миграции.

## Мониторинг

```bash
docker compose -f compose.yaml -f compose.monitoring.yaml up -d --build --wait
```

Prometheus доступен только на `127.0.0.1:9090`, метрики приложения — `/metrics`. Они агрегированы по классу HTTP-статуса; URL, пользователи, cookie, ключи и тексты запросов не собираются. Счётчики сбрасываются при перезапуске процесса. Правила: target недоступен 1 минуту; доля 5xx >5% 2 минуты. Для уведомлений организации отдельно подключается Alertmanager.

## Kubernetes

В CI kind создаёт отдельный кластер, загружает проверенный образ, создаёт случайный Secret, PVC и PostgreSQL, ожидает rollout и проверяет API нагрузкой/безопасностью через port-forward. В постоянном кластере замените образ в stack.yaml на доставленный sha-тег, создайте собственный Secret `questlab-secrets` с `postgres-password` и `database-url`, затем примените манифесты. Не коммитьте Secret. Включите HTTPS/COOKIE_SECURE=true на внешнем сервере; текущий профиль использует локальный port-forward, не публичный Ingress.

## Юзабилити и дальнейшее развитие

Эвристическая проверка сохранённых экранов: видны основные действия; этап и прогресс отображаются; секретный ключ закрыт; генерация требует ручной проверки; мобильное меню перестраивается. Ограничения: физические телефоны и независимый пользовательский пилот не проверены. Следующие требования: пилот с авторами/игроками, распределённый лимитер, миграции, политика удаления ИИ-истории и полноценный HTTPS-стенд.

Источники по реализации: [kind](https://kind.sigs.k8s.io/docs/user/quick-start/), [Kubernetes probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/), [GitHub artifacts](https://docs.github.com/en/actions/using-workflows/storing-workflow-data-as-artifacts).
