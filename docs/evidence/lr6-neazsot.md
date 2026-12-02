# ЛР6 · Третьякова Анастасия Владимировна · @neazsot

Т.МО41, команда 5. В ЛР5 я тестировала данные и модель. В ЛР6 моя задача — проверить, может ли приложение создать файл в каталоге `/app`.

Командная задача — собрать образ и подтвердить готовность API. [Issue №14](https://github.com/neazsot/T26_MLOps/issues/14) · [PR №15](https://github.com/neazsot/T26_MLOps/pull/15)

Образ `mlops-flight-delay:lr6-e61fe55` собран из коммита `e61fe55`. Image ID — `sha256:cb199e0e16d5308077ffb87b55eb7c10b36df6d2fab728441a063e9ac9e24b98`.

## Проверка с Codex

Я попросила Codex выполнить команду `touch` в учебном контейнере. В ответ я получила следующий вывод.

```text
$ docker exec lr6-personal-check touch /app/lr6-probe
touch: cannot touch '/app/lr6-probe': Read-only file system
```

Команда пыталась создать файл рядом с приложением. Параметр Compose `read_only: true` запрещает запись в корневую файловую систему. Для временных файлов выделен отдельный `tmpfs` в `/tmp`. Фактические настройки сохранены в [отчёте inspect](../../reports/container/lr6-inspect.txt).

## Личное воспроизведение

Я запустила подготовленную команду в графическом терминале Codex и сделала скриншот ошибки подключения к Docker Engine.

```text
dial unix /var/run/docker.sock: connect: no such file or directory
```

Команда остановилась при подключении к Docker Engine, до выполнения `touch` в контейнере. Из дополнительной проверки Codex я узнала, что в этом терминале отсутствовал и файл сокета `/run/codex-docker/docker.sock`.

Чтобы завершить личную проверку, я запущу сервис на машине с работающим Docker Engine и повторю команду `docker compose exec app touch /app/lr6-probe`. [Инструкция по запуску](../../reports/container/README.md)
