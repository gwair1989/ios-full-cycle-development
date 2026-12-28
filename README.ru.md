# iOS Full Cycle Development

[English](README.md) · **Русский**

`ios-full-cycle-development` объединяет подготовку существующего iOS-проекта, разработку на Swift и SwiftUI и проверку результата в Codex и Claude Code. Выберите `ios-change` для задачи целиком или вызовите любой из 11 навыков напрямую. Для работы над интерфейсом передайте ссылку Figma, файл FigCraft или текстовые требования.

[Скачать плагин 0.2.1 (ZIP)](https://github.com/gwair1989/ios-full-cycle-development/releases/download/v0.2.1/ios-full-cycle-development-0.2.1.zip) · [Руководство на русском (HTML)](https://github.com/gwair1989/ios-full-cycle-development/releases/download/v0.2.1/best-practices.ru.html) · [English (HTML)](https://github.com/gwair1989/ios-full-cycle-development/releases/download/v0.2.1/best-practices.html)

Оба руководства работают без интернета. При переключении языка сохраняются выбранный сценарий, клиент, данные в полях и отметки в чек-листе.

## Установка плагина

Клонируйте репозиторий в каталог, который будете использовать для обновлений.

```sh
git clone https://github.com/gwair1989/ios-full-cycle-development.git
cd ios-full-cycle-development
```

Если вы скачали ZIP-архив, распакуйте его и перейдите в каталог с `plugin.json`. Выполните команды для своего клиента из этого каталога и сохраните его после установки.

**Codex**

```sh
codex plugin marketplace add "$PWD"
codex plugin add ios-full-cycle-development@ios-full-cycle-development-local
```

**Claude Code**

```sh
claude plugin marketplace add "$PWD"
claude plugin install ios-full-cycle-development@ios-full-cycle-development-local
```

Откройте новую сессию в каталоге приложения. В списке навыков выберите полное имя с префиксом `ios-full-cycle-development:`. Установка регистрирует команды. Работу с проектом, макетом и устройством агент начинает по запросу.

## Примеры вызова

Каждая строка представляет отдельную задачу в Codex. Чтобы продолжить задачу, укажите её идентификатор.

```text
$ios-full-cycle-development:prepare-ios-project Подготовь проект. Сохрани план CI и текущую архитектуру.
$ios-full-cycle-development:ios-change Исправь потерю избранного после перезапуска. Начни с воспроизведения.
$ios-full-cycle-development:ios-change Сделай поиск по <ссылка на Figma>. Задача search-retry, пока только UI.
$ios-full-cycle-development:ios-change Продолжи search-retry. Повтор должен отправлять ровно один запрос.
$ios-full-cycle-development:swiftui-adaptivity-check Проверь экран поиска на поддерживаемых размерах. Только отчёт.
```

В Claude Code используйте `/` перед тем же полным именем.

```text
/ios-full-cycle-development:prepare-ios-tests Выясни, почему проверки занимают 15 минут. Ничего не меняй.
/ios-full-cycle-development:figma-feature-spec Подготовь спецификацию по <ссылка на Figma>.
```

## Как выбрать навык

| Навык | Результат |
|---|---|
| [ios-change](skills/ios-change/SKILL.md) | Новая задача или продолжение, от сценария до проверок. По Figma, FigCraft или тексту |
| [prepare-ios-project](skills/prepare-ios-project/SKILL.md) | Аудит, точечная настройка или подготовка проекта, команд сборки и документации |
| [prepare-ios-tests](skills/prepare-ios-tests/SKILL.md) | Диагностика медленных проверок и, по отдельному запросу, настройка уровней тестирования и лимитов |
| [figma-full-cycle](skills/figma-full-cycle/SKILL.md) | Прямой вход в тот же процесс разработки по Figma с этапами 0–8 |
| [figma-feature-spec](skills/figma-feature-spec/SKILL.md) | Спецификация по макету, сценарии и список ресурсов |
| [import-figma-assets](skills/import-figma-assets/SKILL.md) | Импорт графики в каталог Xcode |
| [figma-design-compare](skills/figma-design-compare/SKILL.md) | Сравнение реализации с выбранной версией дизайна |
| [swiftui-adaptive-layout](skills/swiftui-adaptive-layout/SKILL.md) | Адаптивная вёрстка SwiftUI и ревью |
| [swiftui-compact-layout](skills/swiftui-compact-layout/SKILL.md) | Проверка и подгонка экрана под малую высоту |
| [swiftui-adaptivity-check](skills/swiftui-adaptivity-check/SKILL.md) | Проверка размеров, состояний и поддерживаемых конфигураций |
| [device-usage](skills/device-usage/SKILL.md) | Согласованные проверки на подключённом iPhone через Device Hub |

## Как проходит задача

1. Агент проверяет рабочий каталог, Git, инструкции модуля, активную задачу и команды проекта. Полная подготовка выполняется по запросу. Если проект уже настроен, агент использует его решения.
2. Для исправления ошибки агент воспроизводит дефект, проверяет минимальное исправление и смежные сценарии. Для UI по тексту он использует критерии задачи, проверяет интерфейс и применимые регрессии.
3. [Маршрут по макету](skills/ios-change/references/design.md) сохраняет этапы 0–8. В режиме `ui-first` после проверки UI на этапе 6 агент отмечает результат как `prototype/UI-only`. Когда появляются требования, он продолжает ту же задачу и перепроверяет затронутые состояния.
4. Агент сопоставляет каждый обязательный сценарий с результатом, выполняет проверки проекта и отдельно сообщает о недоступных проверках и состоянии CI. Публикация, PR и слияние требуют отдельного разрешения.

Для задач по макету используются существующий документ требований, `docs/<feature>_PIPELINE.md` и `docs/<feature>_UI_PLAN.json`. При продолжении [валидатор](skills/ios-change/references/ui-plan-contract.md) сверяет исходную базу, источник, документ, узел, версию макета и связь с задачей. `--check-recorded` проверяет сохранённый путь, схему, фазу, статус и SHA-256 плана. Для небольших исправлений без макета достаточно записи в принятом процессе проекта.

## Источники дизайна

`ios-change` выбирает [источник](skills/_ios-full-cycle-shared/references/design-source.md) по ссылке Figma или сохранённому файлу `.figcraft`. Команды `figma-feature-spec`, `import-figma-assets` и `figma-design-compare` работают с обоими источниками. `figma-full-cycle` остаётся отдельным входом для Figma.

```text
$ios-full-cycle-development:ios-change Реализуй оформление заказа по ~/Design/Checkout.figcraft, фрейм 42. Пока только UI.
$ios-full-cycle-development:figma-feature-spec Опиши экраны и ресурсы из ~/Design/Checkout.figcraft, фрейм 42.
```

Для [FigCraft](skills/_ios-full-cycle-shared/references/figcraft.md) добавьте официальный [figcraft-cli](https://github.com/storytold/figcraft/releases) в PATH или подключите FigCraft MCP в режиме headless. Проверено с CLI 0.21.0. Список страниц и фреймов можно получить через Python. Для чтения свойств, рендера и экспорта нужен CLI или MCP. Доступ к Figma не требуется. Если ID неизвестен, укажите файл и опишите нужный экран. Агент найдёт подходящие фреймы. При продолжении он сверит SHA-256 документа и принадлежность узлов выбранному фрейму. Сохраните изменения в редакторе перед продолжением.

[Сравнение с макетом](skills/_ios-full-cycle-shared/references/design-geometry.md) учитывает размеры экранов в пунктах. При смене размера пайплайн проверяет видимость обязательных элементов. Apple Vision локально ищет пропавшие подписи, в том числе внутри иллюстраций. По замерам границ можно определить сторону и величину обрезки. Подозрительные места проверяют на исходных снимках.

## Если нужны только отдельные навыки

Плагин устанавливается целиком. Для выборочной установки используйте `install.sh` как отдельный способ подключения. При установке с `--copy` используйте короткие команды `$prepare-ios-tests` в Codex или `/prepare-ios-tests` в Claude Code. При установке ссылками Codex может сохранить префикс из каталога плагина. В проверенной версии такой вызов выглядит как `$ios-full-cycle-development:prepare-ios-tests`. Выбирайте имя из списка текущего клиента.

```sh
# Предварительный просмотр без записи
./install.sh --target "$HOME/.agents/skills" --copy --skill prepare-ios-project --dry-run

# Два навыка в Codex
./install.sh --target "$HOME/.agents/skills" --copy --skill prepare-ios-project --skill prepare-ios-tests

# Переносимая копия для Claude Code
./install.sh --target "$HOME/.claude/skills" --copy --skill swiftui-adaptivity-check
```

- По умолчанию установщик создаёт ссылки в `~/.claude/skills`. Укажите `--target` явно для другого каталога. Пропустите `--skill`, чтобы установить все навыки. Для переносимой установки с `--copy` сохраняйте каталог вместе с зависимостями.
- [Список зависимостей](tools/skills.json) определяет состав установки. Например, `prepare-ios-tests` добавляет только общие файлы. `ios-change` добавляет шесть навыков для работы с макетами и SwiftUI. Подготовка, тестовый режим и управление iPhone подключаются отдельно при необходимости. `_ios-full-cycle-shared` содержит материалы и скрипты, у него нет собственной команды.
- При конфликте установка останавливается до замены файлов. После проверки различий `--force` перенесёт конфликтующие элементы в `.skill-backups` рядом с целевым каталогом. `--uninstall` удаляет только ссылки на этот экземпляр пакета. Чужие ссылки и копии сохраняются. Если на выбранный навык ссылается другой установленный навык, удаление блокируется.

## Переход с прежних версий

Сохраните прежние исходники до проверки новой установки. Во избежание двойных подсказок подключайте одну версию навыка в каждом клиенте. Проверьте локальные изменения перед отключением старой версии.

| Прежний вызов в Codex | Вызов в новом плагине |
|---|---|
| `$prepare-ios-project` | `$ios-full-cycle-development:prepare-ios-project` |
| `$prepare-ios-tests` | `$ios-full-cycle-development:prepare-ios-tests` |
| `$figma-full-cycle:figma-full-cycle` | `$ios-full-cycle-development:figma-full-cycle` или `$ios-full-cycle-development:ios-change` |
| `$figma-full-cycle:figma-design-compare` | `$ios-full-cycle-development:figma-design-compare` |

У остальных команд Figma меняется только префикс. Для продолжения укажите ID или путь к существующей задаче. Новые задачи используют манифест 18 и UI Plan 2. Задачи Figma с манифестом 17 и UI Plan 1 продолжаются без миграции. [Правила продолжения](skills/ios-change/references/resume.md) сохраняют исходную базу и историю. Встроенные команды приложения обновляйте отдельно. Установка плагина не заменяет проектные скрипты.

## Структура репозитория

У каждой команды есть своя папка [`skills/<имя>/`](skills) с инструкцией `SKILL.md` и описанием для Codex в `agents/openai.yaml`. Файлы, которые нужны только одному навыку, хранятся рядом с ним.

| Каталог | Содержимое |
|---|---|
| `skills/<имя>/references/` | Инструкции для отдельных задач. Адаптеры клиентов и этапы работы с макетом находятся в [`ios-change/references/`](skills/ios-change/references). |
| `skills/<имя>/assets/` и `templates/` | Файлы для использования в проекте, например [конфигурация CI](skills/prepare-ios-project/assets/ci) и [шаблоны задачи](skills/ios-change/templates). |
| `skills/<имя>/scripts/` | Вспомогательные скрипты и их тесты в `scripts/tests/`. |
| [`skills/_ios-full-cycle-shared/`](skills/_ios-full-cycle-shared) | Проверки, настройки, инструкции и ресурсы, общие для нескольких сценариев. |
| [`tools/`](tools) | Установщик, зависимости навыков, проверка пакета и тесты установки. |
| [`docs/`](docs) и [`assets/`](assets) | Офлайн-руководства и значок плагина. |

## Требования и проверка

- Для скриптов нужен Python 3.9+. Для операций Xcode пакет сохраняет требование исходных навыков о версии 27.3+ на macOS и в CI. Используются команды и план тестирования проекта.
- Для чтения Figma нужен авторизованный Figma MCP. В полном маршруте Figma этап 5 также проверяет наличие `FIGMA_ACCESS_TOKEN`. Не добавляйте значения ключей в файлы задачи или сообщения. Для работы с физическим iPhone нужны отдельное разрешение и подходящее подключение.
- Для тестов пакета нужны macOS, Git, Swift, `sips` и Node.js 22+. Запустите `./check.sh --quick` для одного интерпретатора или `./check.sh` для доступных версий Python. Тесты используют временные каталоги и локальные примеры. Реальное приложение, доступ к макету и облачный CI проверяются в рамках конкретной задачи.
- Исходные версии для сборки — `prepare-ios-project` (`9bf69b2`) и `figma-full-cycle` 1.4.2 (`eb17f08`). Условия использования приведены в [LICENSE](LICENSE) и [лицензии device-usage](skills/device-usage/LICENSE).
