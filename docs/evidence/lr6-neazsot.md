# ЛР6 · Третьякова Анастасия Владимировна · @neazsot

Т.МО41, команда 5. В ЛР5 зона работы охватывала тесты данных и модели. Тема индивидуальной проверки ЛР6 — защита файловой системы контейнера.

Командная задача — собрать образ и подтвердить готовность API. [Issue №14](https://github.com/neazsot/T26_MLOps/issues/14) · [PR №15](https://github.com/neazsot/T26_MLOps/pull/15)

Образ `mlops-flight-delay:lr6-e61fe55` собран из коммита `e61fe55`. Image ID — `sha256:cb199e0e16d5308077ffb87b55eb7c10b36df6d2fab728441a063e9ac9e24b98`.

## Проверка с Codex

По запросу участницы Codex выполнил команду в учебном контейнере с корневой файловой системой в режиме чтения.

```text
$ docker exec lr6-personal-check touch /app/lr6-probe
touch: cannot touch '/app/lr6-probe': Read-only file system
```

Команда пыталась создать файл рядом с приложением. Параметр Compose `read_only: true` запрещает запись в корневую файловую систему. Для временных файлов выделен отдельный `tmpfs` в `/tmp`. Фактические настройки сохранены в [отчёте inspect](../../reports/container/lr6-inspect.txt).

## Личное воспроизведение

Участница запустила подготовленную команду в графическом терминале Codex. Скриншот личного запуска показывает сообщение Docker CLI:

```text
dial unix /var/run/docker.sock: connect: no such file or directory
```

Команда остановилась при подключении к Docker Engine, до выполнения `touch` в контейнере. Codex дополнительно проверил доступность альтернативного сокета `/run/codex-docker/docker.sock` в том же терминале: файл отсутствовал.

Для завершения личной проверки на машине с работающим Docker Engine запустить сервис по [инструкции ЛР6](../../reports/container/README.md) и выполнить `docker compose exec app touch /app/lr6-probe`.
