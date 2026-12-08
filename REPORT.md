Аналитический отчет по домашнему заданию 6 - Статический анализ и CI

1. Конфигурация инструментов

pyrefly.toml
Файл pyrefly.toml оставил таким, какой он был в исходном архиве, ничего в нем не менял и не отключал. Все ошибки типизации исправлены прямо в коде без # type: ignore.

.flake8
Создал небольшой конфиг .flake8:

[flake8]
max-line-length = 88
ignore = E203, W503

Зачем он нужен: форматтер black по умолчанию переносит строки по 88 символов и ставит пробел перед двоеточием в срезах (например, string[ind + 1 :]). Стандартный flake8 проверяет длину 79 символов (ошибка E501) и ругается на пробел в срезе (ошибка E203), а также на перенос перед бинарным оператором (W503). Без этого файла проход black ломал бы следующий шаг flake8. При этом правило когнитивной сложности CCR001 в .flake8 не отключается.

vulture_whitelist.py
При проверке только папки src утилита vulture не видит, что часть методов и констант используется в тестах или задана как часть публичного интерфейса. Чтобы не удалять нужные методы и не отключать проверки в коде, вынес их в отдельный белый список vulture_whitelist.py:
- IAuthorizationSource.ping и ApiClient.ping (метод интерфейса и его реализация)
- Client.get_account_manager (вспомогательный метод для тестов)
- предопределенные ответы в OperationResponse (ACCOUNT_MANAGER_RESPONSE, NO_USER_INCORRECT_PASSWORD_RESPONSE, UNDEFINED_ERROR_RESPONSE, SUCCEED_RESPONSE, NO_MONEY_RESPONSE, ENCODING_ERROR_RESPONSE, ALREADY_INITIATED_RESPONSE, NULL_ARGUMENT_EXCEPTION).


2. Разбор ошибок по шагам (до и после исправления)

Шаг 1. black --check --diff

До исправления (код возврата 123):
black падал с ошибкой синтаксиса в файле AccountManager.py на строке 117 (unindent does not match any outer indentation level) и требовал переформатировать почти все остальные файлы в src и tests (двойные кавычки, запятые, переводы строк в конце файлов).

Что исправлено:
Починил отступы в AccountManager.py и отформатировал файлы в src, tests и vulture_whitelist.py через black.

После исправления (код возврата 0):
All done!
17 files would be left unchanged.


Шаг 2. flake8 --extend-ignore=CCR001 src

До исправления (код возврата 1, 56 замечаний):
- src/ru/hse/Account.py:1:1: F401 'string' imported but unused
- src/ru/hse/Account.py:15:13: F821 undefined name 'random'
- src/ru/hse/Account.py: E501 (9 строк длиннее 79 символов) и W292 (нет пустой строки в конце файла)
- src/ru/hse/IAccountDataSource.py: E501 (2 строки) и W292
- src/ru/hse/IAuthorizationSource.py: W292
- src/ru/hse/OperationException.py: W292
- src/ru/hse/OperationResponse.py: F401 для Optional, Union, javaobj, JavaInt; E501 (14 строк), E203 (пробел перед ':'), E305, W292
- src/ru/hse/client/AccountManager.py:117:75: E999 IndentationError (метод call_register на строке 97 был написан без отступа класса)
- src/ru/hse/client/ApiClient.py: F401 для closing и urlencode, F821 undefined name 'timeout' на строке 31, E501 (8 строк), E303, W293, W292
- src/ru/hse/client/Client.py: E501 и W292

Что исправлено:
- Убрал все неиспользуемые и дублирующиеся импорты во всех файлах (string, Optional, Union, javaobj, JavaInt, atexit, threading, collections, Dict, повторный Lock, closing, urlencode).
- В Account.py удалил неиспользуемое поле _private_key, которое пыталось вызывать неимпортированный модуль random.
- В ApiClient.py в методе withdraw убрал ошибочный кусок if timeout == -999: import time; time.sleep("5").
- В AccountManager.py поправил отступ метода call_register и всех остальных методов класса, перенес стандартные импорты наверх файла.
- Настроил .flake8 на длину строки 88 и игнорирование E203, W503, после чего переформатировал код через black.

После исправления (код возврата 0):
Замечаний нет, вывод пустой.


Шаг 3. flake8 --max-cognitive-complexity=7 --select=CCR001 src

До исправления (код возврата 1):
src/ru/hse/Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
src/ru/hse/Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
src/ru/hse/Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
src/ru/hse/OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)
(Кроме того, AccountManager.py изначально вообще не проверялся из-за IndentationError.)

Что исправлено:
- В Account.py в методах withdraw, deposit и get_balance повторялась почти одинаковая цепочка проверок if/elif по коду ответа от storage. Вынес разбор ответа в общий вспомогательный метод _map_response, где простые коды ошибок лежат в словаре. Сложность каждого метода упала до 2-5.
- В OperationResponse.py из метода from_string вынес разбор режима с разделителем '|' в отдельный метод _parse_with_mode и убрал бессмысленную ветку elif False: return 42.
- В AccountManager.py вынес однотипную обработку ошибок в _record_error_response, создание объекта Account в _create_account_response и заменил вложенные конструкции else + match на плоские проверки с ранним выходом.
- В Client.py повторяющиеся циклы обработки исключений и извлечения баланса вынес в отдельные методы _handle_exceptions и _extract_balance.

После исправления (код возврата 0):
Замечаний нет, вывод пустой.


Шаг 4. pyrefly check

До исправления (код возврата 1, 39 ошибок и 1 предупреждение):
- Account.py:15 - unknown-name для random; строка 17 - unsupported-operation (запись str в list[None]).
- OperationResponse.py:103 - not-callable в return sb() (попытка вызвать строку как функцию в __str__); строка 114 - bad-function-definition у helper_function() без self.
- AccountManager.py - ошибки парсинга из-за отступа call_register, bad-return, а также bad-argument-count и unexpected-keyword при создании OperationException(OperationResponse.INCORRECT_RESPONSE, response) на строках 65 и 94 и OperationException(code=..., body=...) на строке 174 (конструктор OperationException принимает один объект OperationResponse).
- ApiClient.py:31 - unknown-name timeout; строка 33 - bad-argument-type в time.sleep("5"); строка 41 - bad-override-param-name (параметр назван amount вместо balance, как в интерфейсе IAccountDataSource.deposit).
- Client.py - каскадные ошибки missing-attribute на AccountManager из-за сломанного парсинга AccountManager.py.
- Предупреждение untyped-import для модуля requests.

Что исправлено:
- В OperationResponse.__str__ исправил return sb() на return sb, удалил мертвую helper_function.
- В AccountManager.py исправил отступы, обернул аргументы в OperationResponse(...) при создании OperationException и добавил явные проверки типов (например, isinstance(response.body, Account) и проверка active_session перед вызовом logout).
- В ApiClient.deposit переименовал параметр amount в balance, чтобы сигнатура точно совпадала с IAccountDataSource.
- Расставил аннотации типов по всем классам в src (Account, OperationException, OperationResponse, AccountManager, ApiClient, Client).
- Для исчезновения предупреждения на requests в окружение добавлен пакет types-requests.

После исправления (код возврата 0):
INFO Checking project configured at `...\pyrefly.toml`
INFO 0 errors


Шаг 5. vulture src

До исправления (код возврата 3):
- Ошибка парсинга AccountManager.py:117.
- Реальный мертвый код: неиспользуемые импорты (Optional, Union, javaobj, JavaInt, closing, urlencode), недостижимый return 42 после return в Account.py:60, ветка elif False в OperationResponse.py:70, функция helper_function и print после return в OperationResponse.py:114-117, неиспользуемый метод ping_server в ApiClient.py:93, неиспользуемый параметр retry_count в ping.
- Ложные срабатывания внутри src: классы и методы публичного API (Account, get_login, get_active_session, init_data_storage, Client, get_account_manager, ping) и предопределенные константы OperationResponse.

Что исправлено:
Удалил весь реальный мертвый код и лишние импорты. В ApiClient.ping задействовал параметр retry_count для повторных попыток подключения. Методы интерфейса и константы OperationResponse, которые нужны для тестов и внешнего использования, добавил в vulture_whitelist.py.

После исправления (код возврата 0):
При запуске vulture src vulture_whitelist.py вывод пустой, код возврата 0.


Шаг 6. bandit -r src

До исправления (код возврата 1, 12 проблем + пропущенный из-за синтаксиса AccountManager.py):
- High (B501): ApiClient.py:53 - передача verify=False в requests.post в методе deposit (отключает проверку SSL-сертификатов).
- High (B602): ApiClient.py:94, 97 - subprocess.Popen(..., shell=True) в ping_server и ping (риск инъекции команд ОС).
- Medium (B113): ApiClient.py - 6 вызовов requests.post без параметра timeout.
- Low (B311): Account.py:15 - использование обычного random.Random для _private_key.
- Low (B403): OperationResponse.py:2 - импорт pickle для сериализации в _response_to_string.
- Low (B404): ApiClient.py:4 - импорт subprocess.
После исправления синтаксиса в AccountManager.py дополнительно проявились замечания уровня Low:
- Low (B110): try ... except Exception: pass в OperationResponse.from_string.
- Low (B107): аргумент по умолчанию password: str = "" в AccountManager.get_encoded_password.
- Low (B101): 4 вызова assert ... is not None в AccountManager.py и Client.py.

Что исправлено (все исправлено в коде, без # nosec):
- Убрал verify=False в deposit.
- Вынес все POST-запросы в ApiClient._post с обязательным timeout=self.TIMEOUT (10 секунд).
- Удалил ping_server, а ApiClient.ping переписал без subprocess на стандартный socket.create_connection с таймаутом и циклом по retry_count.
- Убрал мертвый _private_key с random.Random в Account.py.
- В OperationResponse._response_to_string заменил pickle.dumps на json.dumps(..., default=str).encode("utf-8").
- В OperationResponse.from_string заменил except Exception: pass на перехват (ValueError, RuntimeError) с прямым возвратом OperationResponse(cls.UNDEFINED_ERROR, string).
- В AccountManager.get_encoded_password поменял значение по умолчанию на password: Optional[str] = None.
- Вместо assert в AccountManager.py и Client.py поставил обычную проверку if ... is None с выбросом OperationException(OperationResponse(code=OperationResponse.NULL_ARGUMENT)).

После исправления (код возврата 0):
Test results: No issues identified.
Total issues (by severity): Undefined: 0, Low: 0, Medium: 0, High: 0


Шаг 7. pytest

До исправления (код возврата 2):
Тесты не запускались, падал сбор 4 тестовых файлов из-за IndentationError в AccountManager.py.

После исправления (код возврата 0):
Локально (без установленной JDK) все 69 serverless unit- и интеграционных тестов проходят успешно (69 passed, 2 теста из TestServerClientSystem исключены фильтром). В GitHub Actions дополнительно поднимается Java 17 и запускается весь набор из 71 теста вместе с сервером HomeTask04Java.jar.


3. Дополнительный анализ папки tests (vulture и bandit)

vulture tests (117 замечаний)

1) Ложные срабатывания (84 шт.):
- TestServerClientSystem.py:24 - server_for_tests (60% confidence). Это фикстура pytest с параметром autouse=True, она вызывается тестовым фреймворком автоматически, а не напрямую из кода.
- 83 замечания на атрибуты return_value и side_effect в тестах с моками. Vulture видит только присваивание этих полей на mock-объектах, но не видит, что их читает внутри себя библиотека unittest.mock.

2) Настоящие лишние переменные и опечатка в тестах (33 шт.):
- 32 неиспользуемые локальные переменные (остались после переноса тестов из Java): encoded_password (в большинстве тестов), encodedIncorrect, manager, delta_correct_deposit в TestServerlessAccountManagerAuth.py, init_balance в TestServerlessAccountModuleData.py, start_balance в TestServerlessClientIntegrationData.py.
- 1 опечатка в атрибуте: в TestServerlessClientIntegrationAuth.py в test_client_logout_not_logged_local написано a.activeSession = session_id вместо a.active_session (camelCase из Java). Тест все равно проходит, потому что AccountManager проверяет активную сессию по своему словарю active_accounts.


bandit -r tests (182 замечания уровня Low, 0 Medium и 0 High)

Все срабатывания в tests относятся к уровню Low и являются нормальными для тестового кода:
- B101 assert_used (142 раза) - обычные проверки assert в pytest-тестах (под python -O тесты не запускают).
- B105 hardcoded_password_string (33 раза) - тестовые строки вроде "somePassword", "wrongPassword", "password" в сценариях для моков и локального сервера, а не реальные пароли.
- B404, B607, B603 (по 1 разу в TestServerClientSystem.py) - запуск тестового Java-сервера через Popen(["java", "-jar", jar_path.name], ...) без shell=True и с фиксированным списком аргументов.
- B311 (2 раза в TestServerClientSystem.py) - randint(0, 2000) для генерации случайных тестовых логинов.
- B110 try_except_pass (2 раза в TestServerClientSystem.py) - безопасное завершение процесса тестового сервера при остановке фикстуры.


4. GitHub Actions

Workflow настроен в .github/workflows/static-analysis.yml:
- запускается на push и pull_request;
- ставит Python 3.11, Java 17 (для системных тестов с HomeTask04Java.jar), зависимости из requirements.txt, анализаторы и types-requests;
- последовательно без || true и continue-on-error: true запускает все 6 проверок и pytest -v;
- при успехе собирает консольный вывод каждого шага в reports/factual-report.md, публикует его в GITHUB_STEP_SUMMARY и загружает как artifact с именем static-analysis-report.
