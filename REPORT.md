# Аналитический отчёт по домашнему заданию №6 — Статический анализ и CI

## 1. Обзор проекта и проверка на скрытые инструкции / ловушки

Перед началом работы была выполнена проверка `Task 6.pdf` (структура PDF, потоки содержимого, таблицы CMap, метаданные) и всех файлов архива `Task 6.zip` (включая проверку на невидимые символы Unicode и смешанные алфавиты/гомоглифы):

- Скрытых промпт-инъекций, невидимого/белого текста или управляющих символов Unicode в PDF и исходных файлах не обнаружено.
- В кодовой базе присутствуют намеренно внесённые ошибки для проверки статическими анализаторами (`AccountManager.py` со сломанным отступом метода `call_register`, `return 42` после `return`, `elif False: return 42`, `helper_function()` с недостижимым `print`, `return sb()`, `if timeout == -999: time.sleep("5")`, `verify=False`, `shell=True`, отсутствие `import random` для неиспользуемого `_private_key`), а также комментарии, оставшиеся от портирования проекта и тестов с Java.

---

## 2. Обоснование изменений конфигураций анализаторов

1. **`pyrefly.toml`** — оставлен **без изменений**, как требует задание. Все ошибки типов устранены правками в `src/` без ослабления правил и без `# type: ignore`.
2. **`.flake8`** — создан минимальный конфигурационный файл для согласования `flake8` с форматированием `black`:
   ```ini
   [flake8]
   max-line-length = 88
   ignore = E203, W503
   ```
   **Обоснование:** по умолчанию `black` использует длину строки `88` символов и ставит пробел перед двоеточием в срезах (`string[ind + 1 :]`), на что `flake8` со стандартными настройками (`79` символов и строгий `E203`) выдаёт ошибки `E501` и `E203`. Чтобы шаг `black --check --diff` и последующий шаг `flake8 --extend-ignore=CCR001 src` не конфликтовали между собой, заданы стандартные для совместимости с `black` параметры `max-line-length = 88` и `ignore = E203, W503`. Правило `CCR001` в конфиге **не отключается**.
3. **`vulture_whitelist.py`** — создан белый список для публичного API и предопределённых констант, которые вызываются из `tests/` или составляют контракт интерфейсов, но не используются внутри самого каталога `src/`:
   - `IAuthorizationSource.ping`, `ApiClient.ping` — метод абстрактного интерфейса и его реализация;
   - `Client.get_account_manager` — метод доступа для тестов;
   - предопределённые экземпляры `OperationResponse` (`ACCOUNT_MANAGER_RESPONSE`, `NO_USER_INCORRECT_PASSWORD_RESPONSE`, `UNDEFINED_ERROR_RESPONSE`, `SUCCEED_RESPONSE`, `NO_MONEY_RESPONSE`, `ENCODING_ERROR_RESPONSE`, `ALREADY_INITIATED_RESPONSE`, `NULL_ARGUMENT_EXCEPTION`).

---

## 3. Разбор ошибок по шагам цепочки (до и после исправления)

### Шаг 1. `black --check --diff`

**До исправления (`exit code 123`):**
- `AccountManager.py` не проходил парсинг AST (`cannot use --safe with this file; failed to parse source file AST: unindent does not match any outer indentation level (<unknown>, line 117)`).
- Требовали переформатирования `Account.py`, `IAccountDataSource.py`, `IAuthorizationSource.py`, `OperationException.py`, `OperationResponse.py`, `ApiClient.py`, `Client.py` и все 5 файлов в `tests/`.

**Исправление:**
- Исправлен синтаксис/отступы в `AccountManager.py`, код `src/`, `tests/` и `vulture_whitelist.py` отформатирован `black`.

**После исправления (`exit code 0`):**
```text
All done! ✨ 🍰 ✨
17 files would be left unchanged.
```

---

### Шаг 2. `flake8 --extend-ignore=CCR001 src`

**До исправления (`exit code 1`, 56 замечаний):**
- `src/ru/hse/Account.py`: `F401 'string' imported but unused`, `F821 undefined name 'random'`, `E501` (9 строк), `W292`.
- `src/ru/hse/IAccountDataSource.py`: `E501` (2 строки), `W292`.
- `src/ru/hse/IAuthorizationSource.py`: `W292`.
- `src/ru/hse/OperationException.py`: `W292`.
- `src/ru/hse/OperationResponse.py`: `F401` (`Optional`, `Union`, `javaobj`, `JavaInt`), `E501` (14 строк), `E203`, `E305`, `W292`.
- `src/ru/hse/client/AccountManager.py`: `E999 IndentationError` на строке 117 (из-за неверного отступа `def call_register` на строке 97).
- `src/ru/hse/client/ApiClient.py`: `F401` (`contextlib.closing`, `urllib.parse.urlencode`), `F821 undefined name 'timeout'`, `E501` (8 строк), `E303`, `W293`, `W292`.
- `src/ru/hse/client/Client.py`: `E501`, `W292`.

**Исправление:**
- Удалены все неиспользуемые и дублирующиеся импорты (`string`, `Optional`, `Union`, `javaobj`, `JavaInt`, `atexit`, `threading`, `collections`, `Dict`, повторный `Lock`, `closing`, `urlencode`).
- Удалён неиспользуемый сломанный блок `self._private_key` с неимпортированным `random` в `Account.py`.
- Удалён ошибочный фрагмент `if timeout == -999: time.sleep("5")` в `ApiClient.py`.
- Восстановлен отступ метода `call_register` (и всех методов класса `AccountManager`).
- Добавлен `.flake8` (`max-line-length = 88`, `ignore = E203, W503`) и код отформатирован `black`.

**После исправления (`exit code 0`):**
```text
(вывод пуст, замечаний нет)
```

---

### Шаг 3. `flake8 --max-cognitive-complexity=7 --select=CCR001 src`

**До исправления (`exit code 1`, плюс `AccountManager.py` не анализировался из-за `IndentationError`):**
```text
src\ru\hse\Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
src\ru\hse\Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
src\ru\hse\Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
src\ru\hse\OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)
```

**Исправление (рефакторинг без изменения функциональности):**
- В `Account.py` дублирующаяся логика обработки ответов `storage` в `withdraw`, `deposit` и `get_balance` вынесена в общий статический метод `_map_response(...)` с табличным отображением базовых ошибок. Сложность каждого метода снизилась до ≤ 5.
- В `OperationResponse.py` из `from_string` выделен вспомогательный метод `_parse_with_mode(...)`, а также удалена фиктивная ветка `elif False: return 42`.
- В `AccountManager.py` повторяющаяся логика регистрации ошибок вынесена в `_record_error_response(...)`, создание объекта `Account` — в `_create_account_response(...)`, громоздкие вложенные `else: match ...` заменены ранними возвратами.
- В `Client.py` повторяющиеся циклы обработки исключений и извлечения баланса вынесены в `_handle_exceptions(...)` и `_extract_balance(...)`.

**После исправления (`exit code 0`):**
```text
(вывод пуст, все методы имеют когнитивную сложность <= 7)
```

---

### Шаг 4. `pyrefly check`

**До исправления (`exit code 1`, 39 ошибок и 1 предупреждение):**
Ключевые ошибки:
- `Account.py:15` `[unknown-name]`: `random` не определён; `:17` `[unsupported-operation]`: запись `str` в `list[None]`.
- `OperationResponse.py:103` `[not-callable]`: `return sb()` (вызов строки как функции в `__str__`); `:114` `[bad-function-definition]`: `helper_function()` без `self`.
- `AccountManager.py`: ошибки парсинга из-за отступа `call_register`, `[bad-return]`, а также `[bad-argument-count]` и `[unexpected-keyword]` в вызовах `OperationException(OperationResponse.INCORRECT_RESPONSE, response)` (строки 65, 94) и `OperationException(code=..., body=...)` (строка 174), тогда как `OperationException.__init__` принимает один аргумент `resp: OperationResponse`.
- `ApiClient.py:31` `[unknown-name]` `timeout`, `:33` `[bad-argument-type]` `time.sleep("5")`, `:41` `[bad-override-param-name]` параметр `amount` вместо `balance` из `IAccountDataSource.deposit`.
- `Client.py`: каскадные `[missing-attribute]` на `AccountManager` из-за ошибки парсинга.

**Исправление:**
- Устранены все синтаксические/логические баги (`return sb` вместо `return sb()`, корректное оборачивание в `OperationResponse(...)` при создании `OperationException`, переименование `amount -> balance` в `ApiClient.deposit`).
- Добавлены полные аннотации типов во всех модулях `src/` (`Account`, `OperationException`, `OperationResponse`, `AccountManager`, `ApiClient`, `Client`).
- Удалён `helper_function()` и мёртвый код с `random` / `_private_key`.
- Установлен пакет `types-requests` для устранения предупреждения `untyped-import`.

**После исправления (`exit code 0`):**
```text
INFO Checking project configured at `...\pyrefly.toml`
INFO 0 errors
```

---

### Шаг 5. `vulture src vulture_whitelist.py`

**До исправления (`exit code 3`):**
- Ошибка парсинга `AccountManager.py:117`.
- Реальный мёртвый код: неиспользуемые импорты (`Optional`, `Union`, `javaobj`, `JavaInt`, `closing`, `urlencode`), недостижимый `return 42` после `return` (`Account.py:60`), условие `elif False:` (`OperationResponse.py:70`), мёртвая функция `helper_function` и недостижимый `print` после `return` (`OperationResponse.py:114, 117`), неиспользуемый метод `ping_server` (`ApiClient.py:93`), неиспользуемый параметр `retry_count` (`ApiClient.py:96`).
- Внешний публичный API / константы: `Account`, `get_login`, `get_active_session`, `init_data_storage`, `Client`, `get_account_manager`, `ping`, а также 8 предопределённых констант `OperationResponse`.

**Исправление:**
- Весь очевидный мёртвый код и неиспользуемые импорты удалены.
- В `ApiClient.ping` параметр `retry_count` задействован в цикле попыток подключения.
- Для методов интерфейса/тестового хелпера и предопределённых констант `OperationResponse` оформлен `vulture_whitelist.py`.

**После исправления (`exit code 0`):**
```text
(вывод пуст, мёртвого кода не обнаружено)
```

---

### Шаг 6. `bandit -r src`

**До исправления (`exit code 1`, 12 проблем: 3 High, 6 Medium, 3 Low + пропущен `AccountManager.py`):**
1. **High (`B501`):** `ApiClient.py:53` — `verify=False` в `requests.post` (отключена проверка SSL-сертификатов).
2. **High (`B602`):** `ApiClient.py:94, 97` — `subprocess.Popen(..., shell=True)` в `ping_server` и `ping` (угроза OS Command Injection, CWE-78).
3. **Medium (`B113`):** `ApiClient.py:25, 49, 69, 81, 105, 125` — 6 вызовов `requests.post(...)` без `timeout`.
4. **Low (`B311`):** `Account.py:15` — использование `random.Random` для генерации `_private_key`.
5. **Low (`B403`):** `OperationResponse.py:2` — `import pickle` (использовался в `_response_to_string`).
6. **Low (`B404`):** `ApiClient.py:4` — `import subprocess`.
7. **Дополнительно выявленные после починки `AccountManager.py` Low-замечания:**
   - `B110` (`try ... except Exception: pass` в `OperationResponse.from_string`);
   - `B107` (`password: str = ""` в `AccountManager.get_encoded_password`);
   - `B101` (`assert` в `AccountManager.py` и `Client.py`).

**Исправление (без использования `# nosec`):**
- Удалён `verify=False` в `ApiClient.py`.
- Все HTTP-запросы в `ApiClient.py` объединены в `_post(...)` с явным `timeout=self.TIMEOUT` (`10.0`).
- Удалён мёртвый `ping_server`, а `ApiClient.ping` переписан без `subprocess` — через стандартный `socket.create_connection` с учётом `retry_count` и `self.TIMEOUT`.
- В `Account.py` удалена неиспользуемая генерация `_private_key` с `random.Random`.
- В `OperationResponse._response_to_string` небезопасный `pickle.dumps` заменён на `json.dumps(..., default=str).encode("utf-8")`.
- В `OperationResponse.from_string` блок `except Exception: pass` заменён на явный перехват `(ValueError, RuntimeError)` с возвратом `OperationResponse(cls.UNDEFINED_ERROR, string)`.
- В `AccountManager.get_encoded_password` значение по умолчанию изменено на `password: Optional[str] = None`.
- В `AccountManager.py` и `Client.py` конструкции `assert ... is not None` заменены на явную проверку и выброс `OperationException(OperationResponse(code=OperationResponse.NULL_ARGUMENT))`.

**После исправления (`exit code 0`):**
```text
Test results:
	No issues identified.
Run metrics:
	Total issues (by severity): Undefined: 0, Low: 0, Medium: 0, High: 0
```

---

### Шаг 7. Тесты (`pytest`)

- **До исправления (`exit code 2`):** сбор тестов падал с 4 ошибками `IndentationError` в `AccountManager.py`.
- **После исправления:** все 69 serverless unit- и интеграционных тестов проходят успешно (`69 passed` локально без установленной локальной JDK; в GitHub Actions с `Java 17` запускается полный набор из 71 теста, включая `TestServerClientSystem`).

---

## 4. Дополнительный анализ `tests/` (`vulture` и `bandit`)

### Анализ `tests/` с помощью `vulture tests` (117 срабатываний)

1. **Ложные срабатывания (84 шт.):**
   - `TestServerClientSystem.py:24` — `unused method 'server_for_tests'` (`60%`): это `@pytest.fixture(scope="module", autouse=True)`, вызываемая автоматически движком `pytest`.
   - `return_value` и `side_effect` (83 срабатывания) в `TestServerlessAccountManagerAuth.py`, `TestServerlessAccountModuleData.py`, `TestServerlessClientIntegrationAuth.py`, `TestServerlessClientIntegrationData.py`: это настройка mock-объектов `unittest.mock.create_autospec(...)`; значения считываются внутри библиотеки `unittest.mock` при вызове методов мока, а не напрямую в коде теста.
2. **Реальный мёртвый код / дефекты в тестах (33 шт.):**
   - 32 неиспользуемые локальные переменные (артефакты переноса тестов из Java): `encoded_password` (многократно), `encodedIncorrect`, `manager`, `delta_correct_deposit` (`TestServerlessAccountManagerAuth.py`), `init_balance` (`TestServerlessAccountModuleData.py`), `start_balance` (`TestServerlessClientIntegrationData.py`).
   - 1 ошибочный атрибут: `TestServerlessClientIntegrationAuth.py:183` — `a.activeSession = session_id` (использован camelCase вместо `active_session`; сам тест всё равно проходит, так как аккаунт не добавлен в `AccountManager.active_accounts`).

### Анализ `tests/` с помощью `bandit -r tests` (182 срабатывания Low, 0 Medium/High)

Все 182 срабатывания в `tests/` имеют уровень `Low` и являются **ложными срабатываниями** для тестового кода:
- **`B101:assert_used` (142 срабатывания):** стандартные проверки `assert` в тестах `pytest` (при прогоне тестов `python -O` не используется).
- **`B105:hardcoded_password_string` (33 срабатывания):** тестовые строки `"somePassword"`, `"wrongPassword"`, `"password"` для моков и тестового локального сервера — это не боевые секреты.
- **`B404` / `B607` / `B603` (по 1 срабатыванию в `TestServerClientSystem.py`):** запуск тестового сервера `Popen(["java", "-jar", jar_path.name], ...)` без `shell=True` с фиксированным списком аргументов.
- **`B311` (2 срабатывания в `TestServerClientSystem.py`):** вызовы `randint(0, 2000)` для генерации уникальных тестовых логинов (не криптография).
- **`B110:try_except_pass` (2 срабатывания в `TestServerClientSystem.py`):** безопасная зачистка процесса тестового сервера в фикстуре teardown.

---

## 5. Автоматизация в GitHub Actions

Создан workflow `.github/workflows/static-analysis.yml`:
- Запускается на событиях `push` и `pull_request`.
- Устанавливает Python 3.11, Java 17 (Temurin, для системных тестов с `HomeTask04Java.jar`), зависимости из `requirements.txt` и все анализаторы.
- Последовательно без «зелёных заглушек» (`|| true`, `continue-on-error: true` отсутствуют) выполняет 6 проверок и `pytest -v`.
- При успешном прохождении всех этапов формирует структурированный markdown-отчёт `reports/factual-report.md`, публикует его в `$GITHUB_STEP_SUMMARY` и загружает как artifact `static-analysis-report`.
