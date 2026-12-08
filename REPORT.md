# Аналитический отчет по домашнему заданию 6 — Статический анализ и CI

## 1. Конфигурация инструментов

### `pyrefly.toml`

Файл `pyrefly.toml` оставил таким, какой он был в исходном архиве, ничего в нем не менял и не отключал. Все ошибки типизации исправлены прямо в коде без `# type: ignore`.

### `.flake8`

Создал небольшой конфиг `.flake8`:

```ini
[flake8]
max-line-length = 88
ignore = E203, W503
```

Зачем он нужен: форматтер `black` по умолчанию переносит строки по 88 символов и ставит пробел перед двоеточием в срезах (например, `string[ind + 1 :]`). Стандартный `flake8` проверяет длину 79 символов (ошибка `E501`) и ругается на пробел в срезе (`E203`), а также на перенос перед бинарным оператором (`W503`). Без этого файла проход `black` ломал бы следующий шаг `flake8`. Правило когнитивной сложности `CCR001` в `.flake8` не отключается.

### `vulture_whitelist.py`

При проверке только папки `src` утилита `vulture` не видит, что часть методов и констант используется в тестах или задана как часть публичного интерфейса. Чтобы не удалять нужные методы и не отключать проверки в коде, вынес их в отдельный белый список `vulture_whitelist.py`:

- `IAuthorizationSource.ping` и `ApiClient.ping` (метод интерфейса и его реализация)
- `Client.get_account_manager` (вспомогательный метод для тестов)
- предопределенные ответы в `OperationResponse` (`ACCOUNT_MANAGER_RESPONSE`, `NO_USER_INCORRECT_PASSWORD_RESPONSE`, `UNDEFINED_ERROR_RESPONSE`, `SUCCEED_RESPONSE`, `NO_MONEY_RESPONSE`, `ENCODING_ERROR_RESPONSE`, `ALREADY_INITIATED_RESPONSE`, `NULL_ARGUMENT_EXCEPTION`).

## 2. Разбор ошибок по шагам (до и после исправления)

### Шаг 1. `black --check --diff`

До исправления (код возврата 123):

```text
error: cannot format src/ru/hse/client/AccountManager.py: Cannot parse: 117:4:     def call_login(self, login: str, password: str) -> OperationResponse:
would reformat src/ru/hse/Account.py
would reformat src/ru/hse/OperationResponse.py
would reformat src/ru/hse/client/ApiClient.py
would reformat src/ru/hse/client/Client.py
...
Oh no!
4 files would be reformatted, 4 files would be left unchanged, 1 file would fail to reformat.
```

`black` падал с ошибкой синтаксиса в файле `AccountManager.py` на строке 117 (`unindent does not match any outer indentation level`) и требовал переформатировать файлы в `src` и `tests` (двойные кавычки, запятые, переводы строк в конце файлов).

Что исправлено: починил отступы в `AccountManager.py` и отформатировал файлы в `src`, `tests` и `vulture_whitelist.py` через `black`.

После исправления (код возврата 0):

```text
All done!
17 files would be left unchanged.
```

### Шаг 2. `flake8 --extend-ignore=CCR001 src`

До исправления (код возврата 1, 50+ замечаний):

```text
src/ru/hse/Account.py:1:1: F401 'string' imported but unused
src/ru/hse/Account.py:15:13: F821 undefined name 'random'
src/ru/hse/Account.py:31:80: E501 line too long (81 > 79 characters)
src/ru/hse/Account.py:91:37: W292 no newline at end of file
src/ru/hse/IAuthorizationSource.py:21:13: W292 no newline at end of file
src/ru/hse/OperationResponse.py:3:1: F401 'typing.Optional' imported but unused
src/ru/hse/OperationResponse.py:3:1: F401 'typing.Union' imported but unused
src/ru/hse/OperationResponse.py:5:1: F401 'javaobj' imported but unused
src/ru/hse/OperationResponse.py:9:1: F401 'javaobj.v2.transformers.JavaInt' imported but unused
src/ru/hse/OperationResponse.py:69:82: E203 whitespace before ':'
src/ru/hse/OperationResponse.py:130:1: E305 expected 2 blank lines after class or function definition, found 1
src/ru/hse/client/AccountManager.py:117:75: E999 IndentationError: unindent does not match any outer indentation level
src/ru/hse/client/ApiClient.py:1:1: F401 'contextlib.closing' imported but unused
src/ru/hse/client/ApiClient.py:2:1: F401 'urllib.parse.urlencode' imported but unused
src/ru/hse/client/ApiClient.py:31:16: F821 undefined name 'timeout'
src/ru/hse/client/ApiClient.py:41:5: E303 too many blank lines (2)
... (плюс ошибки E501 и W292 в остальных файлах src)
```

Что исправлено:
- Убрал все неиспользуемые и дублирующиеся импорты во всех файлах (`string`, `Optional`, `Union`, `javaobj`, `JavaInt`, `atexit`, `threading`, `collections`, `Dict`, повторный `Lock`, `closing`, `urlencode`).
- В `Account.py` удалил неиспользуемое поле `_private_key`, которое пыталось вызывать неимпортированный модуль `random`.
- В `ApiClient.py` в методе `withdraw` убрал ошибочный кусок `if timeout == -999: import time; time.sleep("5")`.
- В `AccountManager.py` поправил отступ метода `call_register` и всех остальных методов класса, перенес стандартные импорты наверх файла.
- Настроил `.flake8` на длину строки 88 и `ignore = E203, W503`, после чего переформатировал код через `black`.

После исправления (код возврата 0):

```text
(вывод пустой, замечаний нет)
```

### Шаг 3. `flake8 --max-cognitive-complexity=7 --select=CCR001 src`

До исправления (код возврата 1):

```text
src/ru/hse/Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
src/ru/hse/Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
src/ru/hse/Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
src/ru/hse/OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)
```

Кроме того, `AccountManager.py` изначально вообще не проверялся из-за `IndentationError`.

Что исправлено:
- В `Account.py` в методах `withdraw`, `deposit` и `get_balance` повторялась почти одинаковая цепочка проверок `if/elif` по коду ответа от `storage`. Вынес разбор ответа в общий вспомогательный метод `_map_response`, где простые коды ошибок лежат в словаре. Сложность каждого метода упала до 2-5.
- В `OperationResponse.py` из метода `from_string` вынес разбор режима с разделителем `|` в отдельный метод `_parse_with_mode` и убрал бессмысленную ветку `elif False: return 42`.
- В `AccountManager.py` вынес однотипную обработку ошибок в `_record_error_response`, создание объекта `Account` в `_create_account_response` и заменил вложенные конструкции `else + match` на плоские проверки с ранним выходом.
- В `Client.py` повторяющиеся циклы обработки исключений и извлечения баланса вынес в отдельные методы `_handle_exceptions` и `_extract_balance`.

После исправления (код возврата 0):

```text
(вывод пустой, замечаний нет)
```

### Шаг 4. `pyrefly check`

До исправления (код возврата 1):

```text
ERROR Could not find name `random` [unknown-name] (src/ru/hse/Account.py:15)
ERROR Unsupported operation [unsupported-operation] (src/ru/hse/Account.py:17)
ERROR `str` is not callable [not-callable] (src/ru/hse/OperationResponse.py:103, return sb())
ERROR Bad function definition [bad-function-definition] (src/ru/hse/OperationResponse.py:114, helper_function без self)
ERROR Parse / bad-return / bad-argument-count / unexpected-keyword в src/ru/hse/client/AccountManager.py
ERROR Could not find name `timeout` [unknown-name] (src/ru/hse/client/ApiClient.py:31:16)
ERROR Argument `Literal['5']` is not assignable to parameter `seconds` [bad-argument-type] (src/ru/hse/client/ApiClient.py:33:28)
ERROR Parameter name mismatch `amount` vs `balance` [bad-override-param-name] (src/ru/hse/client/ApiClient.py:41)
...
INFO 30+ errors (плюс предупреждение untyped-import для requests)
```

Что исправлено:
- В `OperationResponse.__str__` исправил `return sb()` на `return sb`, удалил мертвую `helper_function`.
- В `AccountManager.py` исправил отступы, обернул аргументы в `OperationResponse(...)` при создании `OperationException` (конструктор `OperationException` принимает один объект `OperationResponse`) и добавил явные проверки типов (`isinstance(response.body, Account)` и проверка `active_session` перед вызовом `logout`).
- В `ApiClient.deposit` переименовал параметр `amount` в `balance`, чтобы сигнатура точно совпадала с `IAccountDataSource`.
- Расставил аннотации типов по всем классам в `src` (`Account`, `OperationException`, `OperationResponse`, `AccountManager`, `ApiClient`, `Client`).
- Для исчезновения предупреждения на `requests` в окружение добавлен пакет `types-requests`.

После исправления (код возврата 0):

```text
INFO Checking project configured at `pyrefly.toml`
INFO 0 errors
```

### Шаг 5. `vulture src`

До исправления (код возврата 3):

```text
src/ru/hse/client/AccountManager.py:117: unindent does not match any outer indentation level
src/ru/hse/Account.py:60: unreachable code after 'return' (100% confidence)
src/ru/hse/client/ApiClient.py:1: unused import 'closing' (90% confidence)
src/ru/hse/client/ApiClient.py:2: unused import 'urlencode' (90% confidence)
src/ru/hse/client/ApiClient.py:93: unused method 'ping_server' (60% confidence)
src/ru/hse/client/ApiClient.py:96: unused variable 'retry_count' (100% confidence)
src/ru/hse/OperationResponse.py:3: unused import 'Optional' (90% confidence)
src/ru/hse/OperationResponse.py:3: unused import 'Union' (90% confidence)
src/ru/hse/OperationResponse.py:5: unused import 'javaobj' (90% confidence)
src/ru/hse/OperationResponse.py:9: unused import 'JavaInt' (90% confidence)
src/ru/hse/OperationResponse.py:70: unsatisfiable 'if' condition (100% confidence)
src/ru/hse/OperationResponse.py:114: unused function 'helper_function' (60% confidence)
src/ru/hse/OperationResponse.py:117: unreachable code after 'return' (100% confidence)
... (плюс ложные срабатывания на публичных классах/методах API и константах OperationResponse)
```

Что исправлено: удалил весь реальный мертвый код и лишние импорты. В `ApiClient.ping` задействовал параметр `retry_count` для повторных попыток подключения. Методы интерфейса и константы `OperationResponse`, которые нужны для тестов и внешнего использования, добавил в `vulture_whitelist.py`.

После исправления (`vulture src vulture_whitelist.py`, код возврата 0):

```text
(вывод пустой, замечаний нет)
```

### Шаг 6. `bandit -r src`

До исправления (код возврата 1, 12 проблем + пропущенный из-за синтаксиса `AccountManager.py`):

```text
>> Issue: [B311:blacklist] Standard pseudo-random generators are not suitable for security/cryptographic purposes.
   Location: src/ru/hse/Account.py:15:12
>> Issue: [B403:blacklist] Consider possible security implications associated with pickle module.
   Location: src/ru/hse/OperationResponse.py:2:0
>> Issue: [B404:blacklist] Consider possible security implications associated with the subprocess module.
   Location: src/ru/hse/client/ApiClient.py:4:0
>> Issue: [B501:request_with_no_cert_validation] Call to requests with verify=False disabling SSL certificate checks, security issue.
   Location: src/ru/hse/client/ApiClient.py:53:23
>> Issue: [B602:subprocess_popen_with_shell_equals_true] subprocess call with shell=True identified, security issue.
   Location: src/ru/hse/client/ApiClient.py:94:15
>> Issue: [B602:subprocess_popen_with_shell_equals_true] subprocess call with shell=True identified, security issue.
   Location: src/ru/hse/client/ApiClient.py:97:15
>> Issue: [B113:request_without_timeout] Call to requests without timeout (6 раз в ApiClient.py)
Total issues (by severity): Undefined: 0, Low: 3, Medium: 6, High: 3
```

После исправления синтаксиса в `AccountManager.py` дополнительно проявились замечания уровня Low:
- `B110`: `try ... except Exception: pass` в `OperationResponse.from_string`.
- `B107`: аргумент по умолчанию `password: str = ""` в `AccountManager.get_encoded_password`.
- `B101`: 4 вызова `assert ... is not None` в `AccountManager.py` и `Client.py`.

Что исправлено (все исправлено в коде, без `# nosec`):
- Убрал `verify=False` в `deposit`.
- Вынес все POST-запросы в `ApiClient._post` с обязательным `timeout=self.TIMEOUT` (10 секунд).
- Удалил `ping_server`, а `ApiClient.ping` переписал без `subprocess` на стандартный `socket.create_connection` с таймаутом и циклом по `retry_count`.
- Убрал мертвый `_private_key` с `random.Random` в `Account.py`.
- В `OperationResponse._response_to_string` заменил `pickle.dumps` на `json.dumps(..., default=str).encode("utf-8")`.
- В `OperationResponse.from_string` заменил `except Exception: pass` на перехват `(ValueError, RuntimeError)` с прямым возвратом `OperationResponse(cls.UNDEFINED_ERROR, string)`.
- В `AccountManager.get_encoded_password` поменял значение по умолчанию на `password: Optional[str] = None`.
- Вместо `assert` в `AccountManager.py` и `Client.py` поставил обычную проверку `if ... is None` с выбросом `OperationException(OperationResponse(code=OperationResponse.NULL_ARGUMENT))`.

После исправления (код возврата 0):

```text
Test results:
	No issues identified.
Total issues (by severity):
	Undefined: 0
	Low: 0
	Medium: 0
	High: 0
```

### Шаг 7. `pytest`

До исправления (код возврата 2):

```text
collected 0 items / 4 errors
ERROR collecting tests/ru/hse/client/TestServerClientSystem.py
ERROR collecting tests/ru/hse/client/TestServerlessAccountManagerAuth.py
ERROR collecting tests/ru/hse/client/TestServerlessClientIntegrationAuth.py
ERROR collecting tests/ru/hse/client/TestServerlessClientIntegrationData.py
IndentationError: unindent does not match any outer indentation level (AccountManager.py, line 117)
```

После исправления (код возврата 0):

```text
71 passed
```

В GitHub Actions поднимается Java 17 и запускается весь набор из 71 теста вместе с сервером `HomeTask04Java.jar`.

## 3. Дополнительный анализ папки `tests` (`vulture` и `bandit`)

### `vulture tests` (117 замечаний)

1. Ложные срабатывания (84 шт.):
   - `TestServerClientSystem.py:24` — `server_for_tests` (60% confidence). Это фикстура pytest с параметром `autouse=True`, она вызывается тестовым фреймворком автоматически, а не напрямую из кода.
   - 83 замечания на атрибуты `return_value` и `side_effect` в тестах с моками. Vulture видит только присваивание этих полей на mock-объектах, но не видит, что их читает внутри себя библиотека `unittest.mock`.

2. Настоящие лишние переменные и опечатка в тестах (33 шт.):
   - 32 неиспользуемые локальные переменные (остались после переноса тестов из Java): `encoded_password` (в большинстве тестов), `encodedIncorrect`, `manager`, `delta_correct_deposit` в `TestServerlessAccountManagerAuth.py`, `init_balance` в `TestServerlessAccountModuleData.py`, `start_balance` в `TestServerlessClientIntegrationData.py`.
   - 1 опечатка в атрибуте: в `TestServerlessClientIntegrationAuth.py` в `test_client_logout_not_logged_local` написано `a.activeSession = session_id` вместо `a.active_session` (camelCase из Java). Тест все равно проходит, потому что `AccountManager` проверяет активную сессию по своему словарю `active_accounts`.

### `bandit -r tests` (182 замечания уровня Low, 0 Medium и 0 High)

Все срабатывания в `tests` относятся к уровню Low и являются нормальными для тестового кода:
- `B101` (`assert_used`, 142 раза) — обычные проверки `assert` в pytest-тестах (под `python -O` тесты не запускают).
- `B105` (`hardcoded_password_string`, 33 раза) — тестовые строки вроде `"somePassword"`, `"wrongPassword"`, `"password"` в сценариях для моков и локального сервера, а не реальные пароли.
- `B404`, `B607`, `B603` (по 1 разу в `TestServerClientSystem.py`) — запуск тестового Java-сервера через `Popen(["java", "-jar", jar_path.name], ...)` без `shell=True` и с фиксированным списком аргументов.
- `B311` (2 раза в `TestServerClientSystem.py`) — `randint(0, 2000)` для генерации случайных тестовых логинов.
- `B110` (`try_except_pass`, 2 раза в `TestServerClientSystem.py`) — безопасное завершение процесса тестового сервера при остановке фикстуры.

## 4. GitHub Actions

Workflow настроен в `.github/workflows/static-analysis.yml`:
- запускается на `push` и `pull_request`;
- ставит Python 3.11, Java 17 (для системных тестов с `HomeTask04Java.jar`), зависимости из `requirements.txt`, анализаторы и `types-requests`;
- последовательно без `|| true` и `continue-on-error: true` запускает все 6 проверок и `pytest -v`;
- при успехе собирает консольный вывод каждого шага в `reports/factual-report.md`, публикует его в `GITHUB_STEP_SUMMARY` и загружает как artifact с именем `static-analysis-report`.
