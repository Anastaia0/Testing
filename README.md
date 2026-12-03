# Бонусная программа

Практическая работа № 6, вариант 4. Сервис начисляет бонусы за покупки, списывает их при оплате, отменяет начисление при возврате и показывает текущий баланс. Балансы и операции хранятся в SQLite.

## Установка и запуск

Нужен Python 3.11. В PowerShell из папки репозитория выполните:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:ORDER_SERVICE_URL = "http://127.0.0.1:8001"
.\.venv\Scripts\python.exe -m uvicorn bonuses.main:app
```

Документация API открывается по адресу [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Файл БД называется `bonuses.sqlite3`. Путь можно задать переменной `BONUS_DB`.

## API

| Метод и путь | Операция |
|---|---|
| `GET /users/{user_id}/balance` | Получить баланс. Для нового пользователя он равен 0. |
| `POST /bonuses/earn` | Начислить 5% от суммы, оплаченной деньгами, с округлением вниз. |
| `POST /bonuses/spend` | Списать положительное целое количество бонусов в пределах баланса и 30% стоимости заказа. |
| `POST /bonuses/refund` | Отменить начисление за указанный заказ. Если начисленные бонусы уже потрачены, баланс может стать отрицательным. |

Все POST-запросы принимают `userId`, `orderId` и `operationId`. Для списания также передаётся `amount`. Успешный ответ содержит `balance`. Повтор исходного запроса с тем же `operationId` возвращает сохранённый результат. Если использовать этот идентификатор с другими данными, сервис вернёт `409`.

## Order Service

Бонусный сервис запрашивает `GET /orders/{orderId}` у Order Service. В ответе нужны непустые строки `orderId` и `userId`, числовые поля `totalAmount` и `bonusPaid` и строка `status`. Бонусная часть должна быть от нуля до стоимости заказа. Начисление выполняется для `PAID`, списание для `PENDING_PAYMENT`, возврат для `REFUNDED`.

Для операций с заказом нужны доступный Order Service и его данные. Тесты поднимают собственную заглушку, отдельно запускать Order Service для них не нужно.

## Тесты

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q tests/test_unit.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_api.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_contract.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_system.py
```

| Вид | Что проверяется |
|---|---|
| Unit | Расчёт начислений и проверка лимитов без БД и HTTP. |
| API | Запросы к FastAPI, ответы и изменение баланса в тестовой SQLite. Клиент Order Service заменён объектом с подготовленными ответами. |
| Contract | Реальный HTTP-клиент, путь запроса и поля ответов локальной HTTP-заглушки Order Service. |
| System | Запросы к приложению через TestClient, настоящая бизнес-логика и файловая SQLite. HTTP-заглушка заменяет внешний Order Service. |

## Pull requests и коммиты

- [PR № 1 — тесты](https://github.com/Anastaia0/Testing/pull/1)
- [PR № 2 — реализация](https://github.com/Anastaia0/Testing/pull/2)
- [Интерфейс](https://github.com/Anastaia0/Testing/commit/131a1f178980a0463537e61316b0e304440fb979)
- [Red — тесты до реализации](https://github.com/Anastaia0/Testing/commit/9987e7111eade4e2dfdc89c977068f0395284818)
- [Green — реализация](https://github.com/Anastaia0/Testing/commit/78f1e736b8697fbd2c9adcf44357c469070f87f3)
- [Refactor — общие данные для API- и системных тестов](https://github.com/Anastaia0/Testing/commit/4b6cf9024db03e01fb879e84dc15e5a07e797f7d)

Итоговый коммит кода и тестов — [`61601646d57b1944f9da5f0378e817c7fe9cb86a`](https://github.com/Anastaia0/Testing/commit/61601646d57b1944f9da5f0378e817c7fe9cb86a).
