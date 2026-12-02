# ЛР6 · Третьякова Анастасия Владимировна · @neazsot

Т.МО41, команда 5. В ЛР5 я тестировала данные и модель. В ЛР6 моя задача — проверить, может ли приложение создать файл в каталоге `/app`.

Командная задача — собрать образ и подтвердить готовность API. [Issue №14](https://github.com/neazsot/T26_MLOps/issues/14) · [PR №15](https://github.com/neazsot/T26_MLOps/pull/15)

Образ `mlops-flight-delay:lr6-e61fe55` собран из коммита `e61fe55`. Image ID — `sha256:cb199e0e16d5308077ffb87b55eb7c10b36df6d2fab728441a063e9ac9e24b98`.

## Защита файлов приложения

В командной проверке контейнер запретил создание файла в `/app`. Корневая файловая система доступна только для чтения, а для временных файлов выделен `tmpfs` в `/tmp`. Оба параметра зафиксированы в [отчёте inspect](../../reports/container/lr6-inspect.txt).

Для личного воспроизведения я запущу сервис через Compose и проверю запись в оба каталога:

```sh
docker compose exec app touch /app/lr6-probe
docker compose exec app touch /tmp/lr6-probe
```
