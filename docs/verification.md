# Итоговая проверка — 10 декабря 2026 года

Актуальное состояние заменяет предварительные статусы старых журналов. Репозиторий открыт: https://github.com/uliannnna/questlab. Рабочий .env и ключи не опубликованы.

| Проверка | Результат | Свидетельство |
|---|---|---|
| SQLite / PostgreSQL | 44 passed на каждой БД | pytest-lifecycle-*.xml |
| Live GigaChat | Генерация, уточнение и наводка HTTP 200, реальные usage | gigachat-env-live-success.json; gigachat-live-refine-hint.json |
| Нагрузка | 200 чтений, 8 клиентов, 0 ошибок, p95 213.36 мс | load-local.json |
| HTTP-защита | 14 проверок успешны | security-http-local.json |
| Зависимости / Python | pip-audit: известных CVE не найдено; Bandit: нет medium/high | dependency-audit.json; security-bandit.json |
| Мониторинг | Prometheus target questlab up; alert rules загружены | prometheus-live.json |
| Backup/restore | Восстановление в новую БД; совпали 7 таблиц | backup-restore.json |
| Kubernetes | PostgreSQL, PVC и app запущены; health, load/security успешны | kubernetes-*.json и kubernetes-resources.txt |
| Сохранение прогресса | Перезапуск app, завершение и статистика проверены | docker-persistence-smoke.json |
| CI/CD | Тесты, аудит, Docker, Kubernetes; артефакты доставки | GitHub Actions workflow ci.yml |
| UI/юзабилити | Исторические браузерные сценарии и эвристический разбор снимков | screenshots/; отдельный независимый пилот не выполнялся |

Границы: нет постоянного интернет-сервера и внешнего Alertmanager; локальный тест нагрузки не является пределом ёмкости, targeted security не заменяет независимый пентест. Полная матрица десяти этапов: lifecycle.md. Исторические журналы сохранены в evidence/ и не переименованы в новые прогоны.
