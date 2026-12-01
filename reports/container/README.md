# ЛР6. Проверка контейнера

Для повторения сборки перейти на коммит исходного кода образа, указанный ниже. Команды для PowerShell:

```powershell
$env:SHORT_SHA = git rev-parse --short HEAD
$env:APP_PORT = 8080
docker compose build --pull
docker compose up --detach --wait
python scripts/container_smoke.py --base-url "http://127.0.0.1:$env:APP_PORT" --output reports/container/lr6-smoke.json
docker compose exec app id
docker compose down
```

| Риск | Ограничение | Проверка |
|---|---|---|
| Образ собран из непроверенного кода | Runtime получает модель из quality после Ruff, pytest и валидации | Добавить падающий тест во временной копии и повторить build |
| Процесс имеет избыточные права | UID/GID 10001, cap_drop ALL, no-new-privileges | Команда id и параметры HostConfig в inspect |
| В образ попали данные или секреты | Разрешённый список в .dockerignore, выборочный COPY в runtime | Просмотреть /app и docker image history |
| Процесс отвечает до загрузки модели | Healthcheck вызывает /readyz | Запустить временный контейнер с MODEL_PATH=/app/missing.joblib |
| Образ нельзя сопоставить с кодом | Short SHA в имени образа | Сверить тег и image ID в lr6-inspect.txt |
| Сервис пишет в каталог приложения | Read-only filesystem и tmpfs в /tmp | Проверить запись в /app и /tmp |

## Результаты облачной проверки

Коммит образа — `e61fe55`. В Codex использован порт хоста 18086. Для pip во временной копии Dockerfile к двум шагам установки добавлено подключение доверенного CA облачного прокси через BuildKit secret. Полный image ID и настройки процесса записаны в lr6-inspect.txt, ответ API — в lr6-smoke.json.

* При проверке кэша на коммите `9d8fae4` повторная сборка с прежним контекстом дала 9 строк CACHED. После изменения README во временной копии слои установки зависимостей остались в кэше, COPY контекста и проверки quality выполнились повторно.
* При MODEL_PATH=/app/missing.joblib контейнер перешёл в unhealthy, а /readyz вернул HTTP 503.
* Команда touch /app/forbidden завершилась ошибкой Read-only file system. Создание файла в /tmp прошло успешно.
* Во временной копии добавлен тест с assert False. Pytest остановил сборку до выпуска runtime-образа.

Проверки выполнил Codex. Для индивидуальной защиты каждый участник повторяет свою проверку и фиксирует собственную команду, результат и объяснение причины в Evidence Card.
