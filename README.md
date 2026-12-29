# Battleship-Py

Игровой движок игры «Морской бой» и фреймворк для разработки ботов, используемые в лабораторной работе. Краткое руководство по написанию бота — в [BOT_GUIDE.md](BOT_GUIDE.md).

## Быстрый старт

Из корня репозитория (в Linux/WSL — `python3`, в Windows — `python`):

```bash
python3 main.py --bot ParityBot --games 100 --seed 42
```

Должны появиться две строки — против RandomBot и HuntBot (сам с собой ParityBot не играет). Это значит, что движок и боты работают.

Свой бот лежит в `battleship/bots/my_bot.py` (класс `MyBot`):

```bash
python3 main.py --bot MyBot --games 100 --seed 42
```

Серия двух конкретных ботов и повтор для просмотрщика:

```bash
python3 main.py --bot Kozhemyachenko_Bot --opponent Berdnikov_Bot --games 200 --seed 7 \
  --export-json web/public/data/latest.json
```

Турнир между всеми студенческими ботами (быстрый прогон):

```bash
python3 main.py --tournament --games 3 --seed 1
```

Просмотрщик повторов:

```bash
make data      # демо-повтор ParityBot vs HuntBot
make build     # Angular (нужен Node.js; в WSL — Linux-node, см. ниже)
make server    # http://localhost:8000
```

`make` необязателен и в Windows не входит в систему; без него — прямые команды в разделе [«Средство просмотра повторов»](#средство-просмотра-повторов), блок «Без make».

## Требования

- **Python 3.11 или новее** (рекомендуется 3.12). Движок, боты и интерфейс командной строки используют только стандартную библиотеку, поэтому `pip install` не требуется.
- **Node.js 22.22.3+, 24.15+ (LTS) или 26+** и npm — только если требуется собрать средство просмотра повторов на Angular. Рекомендуется LTS 24. Для лабораторной работы с ботами Node.js не нужен.
- **GNU Make** — необязательно. Для каждой цели make ниже приведена эквивалентная прямая команда.
- Современный браузер для средства просмотра повторов. Git требуется только для клонирования или обновления репозитория.

На Windows 10 (22H2) и 11 всё ставится через `winget` из App Installer; PowerShell 5.1 достаточно. GNU Make в Windows не входит в систему — цели `make ...` необязательны, прямые команды приведены ниже.

## Настройка окружения

### Установка инструментов в Windows с помощью winget

`winget` входит в состав App Installer в Windows 10 и 11. Откройте PowerShell и проверьте:

```powershell
winget --version
```

Если команда `winget` не распознаётся, установите или обновите **App Installer** из Microsoft Store либо загрузите Python с сайта [python.org](https://www.python.org/downloads/), а Node.js — с сайта [nodejs.org](https://nodejs.org/en/download).

Установите инструменты с помощью winget:

```powershell
# Python 3.12 (для лабораторной работы требуется версия 3.11 или новее).
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements

# Node.js LTS (24.x) — рекомендуется, особенно на Windows 10; npm входит в состав Node.js.
winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements

# Вместо LTS можно поставить текущую версию (26.x):
# winget install -e --id OpenJS.NodeJS --accept-package-agreements --accept-source-agreements

# Git — только для клонирования или обновления репозитория.
winget install -e --id Git.Git --accept-package-agreements --accept-source-agreements

# GNU Make — необязательно, но с ним короче (make build/data/server).
winget install -e --id ezwinports.make --accept-package-agreements --accept-source-agreements

# uv — необязательный менеджер окружений Python.
winget install -e --id astral-sh.uv --accept-package-agreements --accept-source-agreements
```

Чтобы установить три обязательных инструмента одним циклом:

```powershell
$tools = @("Python.Python.3.12", "OpenJS.NodeJS.LTS", "Git.Git")
foreach ($tool in $tools) {
    winget install --exact --id $tool --accept-package-agreements --accept-source-agreements
}
```

Закройте и снова откройте PowerShell, чтобы новый `PATH` вступил в силу, затем проверьте версии:

```powershell
python --version
node --version
npm.cmd --version   # или npm, если разрешили .ps1-скрипты (см. ниже)
git --version
```

### PowerShell: npm и скрипты

PowerShell на Windows 10 по умолчанию запрещает `.ps1`-скрипты. В PATH от Node.js есть `npm.ps1`, поэтому команда `npm` может упасть с ошибкой «выполнение сценариев отключено в этой системе». Разрешите скрипты для текущего окна:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Это действует только на это окно PowerShell. Без изменения политики вызывайте `npm.cmd` вместо `npm` — так же работают `npm.cmd install` и `npm.cmd run build`. Цели `make` этого не требуют: `make` запускает npm через `cmd`, а не через PowerShell. Та же настройка нужна для активации `.\.venv\Scripts\Activate.ps1` (см. ниже).

`npm` поставляется вместе с Node.js, поэтому отдельно устанавливать его не нужно. Если команда `python` открывает Microsoft Store, отключите псевдонимы `python.exe` и `python3.exe` в разделе **Параметры > Приложения > Дополнительные параметры приложений > Псевдонимы выполнения приложений**. Пакет Python из winget представляет собой полноценный интерпретатор, тогда как псевдоним Microsoft Store им не является.

### Виртуальное окружение Python в Windows

Из корня репозитория:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Если PowerShell отказывается выполнять сценарий активации:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

В результате создаётся локальное для проекта окружение `.venv`. Активируйте его для приведённых ниже команд `python ...`; если активация нежелательна, используйте вместо неё `.\.venv\Scripts\python.exe ...`. Для `make` активация не требуется: Makefile автоматически обнаруживает `.venv\Scripts\python.exe`. Если `python` недоступен, но установлен загрузчик Python, выполните `py -3 -m venv .venv`.

### macOS и Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Если версия `python3` ниже 3.11, используйте `python3.12` вместо `python3`.

В WSL ставьте Node **внутри WSL** (`nvm`, пакет из дистрибутива или локальный архив) и добавьте `bin` в `PATH`. Node/npm, установленные в Windows, видны в WSL как `/mnt/c/...` и не работают с путями `\\wsl.localhost`: `npm install` падает с `EPERM`/`EISDIR`.

### Использование uv (необязательно)

Если установлен [uv](https://docs.astral.sh/uv/), он может создать то же окружение на основе файла `.python-version`:

```bash
uv sync
```

Затем активируйте `.venv`, как описано выше, или добавляйте к командам префикс `uv run`, например: `uv run python main.py --bot MyBot --games 10 --seed 42`.

## Как проверить, что всё работает

В Windows замените `python3` на `python`. Клонируйте репозиторий в короткий путь (`C:\dev\battleship-py`): у Angular глубокие `node_modules`, и при выключенных длинных путях npm может упасть с `ENAMETOOLONG`.

1. **Python и синтаксис.** Нужен Python 3.11+, сторонних пакетов нет:

   ```bash
   python3 --version
   python3 -m compileall -q battleship main.py   # без вывода — всё импортируется
   ```

2. **Движок и эталонные боты.** Короткая серия из корня репозитория:

   ```bash
   python3 main.py --bot ParityBot --games 100 --seed 42
   ```

   Будет две строки `vs RandomBot / HuntBot` (эталонный бот не играет сам с собой; для `MyBot` и студенческих ботов — три, включая `ParityBot`) с числом побед и средним числом выстрелов. `invalid shots` печатается только если они есть; в норме их 0.

3. **Студенческие боты.** Любое имя из таблицы ниже:

   ```bash
   python3 main.py --bot Belinskaya_Bot --games 100 --seed 42
   ```

4. **Два бота между собой.** При том же `--seed` серия воспроизводится:

   ```bash
   python3 main.py --bot Litosov_Bot --opponent Tereshchenko_Bot --games 100 --seed 7
   ```

5. **Турнир.** Быстрый круговой прогон (все пары по 3 партии):

   ```bash
   python3 main.py --tournament --games 3 --seed 1
   ```

   В конце печатается таблица `place / bot / wins / losses / avg shots / invalid`. Полный турнир — `--games 100`.

6. **Просмотрщик.** Сборка и запуск:

   ```bash
   make data
   make build      # заканчивается строкой «Application bundle generation complete»
   make server     # откройте http://localhost:8000
   ```

   На странице должен загрузиться повтор `ParityBot vs HuntBot`: лента пяти этапов, поля и статистика серии. Dev-режим: `make dev` → http://localhost:4200.

7. **WSL.** `which npm` должен указывать на Linux-путь (`/home/...` или `/usr/...`), а не на `/mnt/c/...`: Windows-npm не умеет работать с путями `\\wsl.localhost` и падает на `npm install`.

8. **Make.** `make help` показывает доступные команды и интерпретатор Python, который они используют.

## Лабораторная

В Windows замените `python3` на `python`.

1. Отредактируйте [battleship/bots/my_bot.py](battleship/bots/my_bot.py) — класс `MyBot`, методы `place_ships` и `choose_shot`.
2. Быстрая серия против одного соперника (и повтор для просмотрщика):

   ```bash
   python3 main.py --bot MyBot --opponent RandomBot --games 100 --seed 42 \
     --export-json web/public/data/latest.json
   ```

3. Зачётная серия — не меньше **70 %** побед против каждого эталонного бота:

   ```bash
   python3 main.py --bot MyBot --games 1000 --seed 42
   ```

   Без `--opponent` бот играет против всех трёх эталонных; `invalid shots` в выводе быть не должно (в норме их 0).

Одно и то же значение `--seed` воспроизводит одну и ту же серию. Первый ход в каждой партии случайный, но в серии поровну: каждый бот начинает половину партий — иначе первый ход давал бы одному из двух сильных ботов систематическое преимущество. Во время итераций задавайте небольшое значение `--games`, а для окончательного результата — 1000. Пять этапов и целевой показатель 70 % — в [описании лабораторной](https://github.com/savaleriy/tusur-isit-informatics/blob/main/docs/06-lab-game/Battleship.md) и в `web/src/app/lab-stages.ts`; в [BOT_GUIDE.md](BOT_GUIDE.md) разобран первый бот.

## Турнир

Круговой турнир между студенческими ботами запускается тем же `main.py`:

```bash
python3 main.py --tournament --games 100 --seed 42
```

По умолчанию играют все боты из `STUDENT_BOTS` (сейчас четырнадцать): каждая пара — серия из `--games` партий. В конце печатается таблица:

```text
place  bot                     wins  losses  avg shots  invalid
    1  ...                        ...     ...        ...      ...
```

Места — по числу побед, при равенстве — по среднему числу выстрелов за партию (меньше лучше). `--seed` делает турнир воспроизводимым. Для быстрой проверки ставьте `--games 3`–`20`; полный прогон на 100 партий занимает несколько минут.

Выбрать участников:

```bash
python3 main.py --tournament --tournament-bots Belinskaya_Bot Litosov_Bot --games 200 --seed 7
```

`--tournament` — отдельный режим: он не сочетается с `--bot`, `--opponent` и `--export-json`. `--tournament-bots` без `--tournament` — ошибка.

## Использование make (необязательно)

Если установлен GNU Make, основные команды имеют следующий вид:

```bash
# Показать интерпретатор Python, который будет использовать make.
make help
# Записать демонстрационный повтор для средства просмотра.
make data
# Установить зависимости средства просмотра и собрать приложение Angular.
make build
# Запустить собранное средство просмотра по адресу http://localhost:8000.
make server
# Запустить сервер разработки Angular по адресу http://localhost:4200.
make dev
```

Makefile использует `.venv/Scripts/python.exe` в Windows или `.venv/bin/python` в остальных системах, если соответствующий файл существует. Чтобы принудительно выбрать другой интерпретатор, передайте `PYTHON=...`, например:

```bash
make data PYTHON=.venv/Scripts/python.exe
```

## Параметры командной строки

| Параметр | Назначение |
| - | - |
| `--bot NAME` | бот для серии; по умолчанию ParityBot (не используется с `--tournament`) |
| `--opponent NAME` | единственный соперник вместо трёх эталонных |
| `--games N` | число партий в серии; по умолчанию 1000, для `--tournament` — 100 |
| `--seed N` | зерно генератора случайных чисел для воспроизводимости |
| `--export-json PATH` | сохранить повтор (требуется `--opponent`) |
| `--tournament` | круговой турнир между студенческими ботами |
| `--tournament-bots BOT ...` | участники турнира (по умолчанию все студенческие) |

Имена для `--bot`, `--opponent` и `--tournament-bots` — из таблицы ниже. По умолчанию `--bot ParityBot`, `--games 1000` (в турнире — 100). `--tournament` не сочетается с `--bot`, `--opponent` и `--export-json`.

## Боты

| Класс | Файл | Кто |
| - | - | - |
| `RandomBot`, `HuntBot`, `ParityBot` | `random_bot.py`, `hunt_bot.py`, `parity_bot.py` | эталонные боты, по ним считается гейт 70 % |
| `MyBot` | `battleship/bots/my_bot.py` | шаблон студента — редактируйте его |
| `Litosov_Bot` | `litosov_bot.py` | Литосов Даниил |
| `Tereshchenko_Bot` | `tereshchenko_bot.py` | Терещенко Иван |
| `Belinskaya_Bot` | `belinskaya_bot.py` | Белинская Олеся |
| `Napuda_Bot` | `napuda_bot.py` | Напуда Даниил |
| `Kozhemyachenko_Bot` | `kozhemyachenko_bot.py` | Кожемяченко Даниил |
| `Berdnikov_Bot` | `berdnikov_bot.py` | Бердников Александр |
| `Vedernikov_Bot` | `vedernikov_bot.py` | Ведерников Дмитрий |
| `Tereshchuk_Bot` | `tereshchuk_bot.py` | Терещук Вячеслав |
| `Rubtsova_Bot` | `rubtsova_bot.py` | Рубцова Анастасия |
| `Ilyin_Bot` | `ilyin_bot.py` | Ильин Матвей |
| `Namdakov_Bot` | `namdakov_bot.py` | Намдаков Аюша |
| `Vdovin_Bot` | `vdovin_bot.py` | Вдовин Константин |
| `Anikin_Bot` | `anikin_bot.py` | Аникин Егор |
| `Tsydenova_Bot` | `tsydenova_bot.py` | Цыденова Адиса |

Команда без `--opponent` сравнивает выбранного бота с тремя эталонными, с `--opponent` — играет одну серию с указанным ботом:

```bash
python3 main.py --bot Belinskaya_Bot --games 1000 --seed 42
python3 main.py --bot Kozhemyachenko_Bot --opponent Berdnikov_Bot --games 200 --seed 7
```

`--tournament` без `--tournament-bots` берёт всех студенческих ботов из таблицы; `--tournament-bots` выбирает подмножество.

## Средство просмотра повторов

Приложение на Angular отображает записанные партии и пять этапов лабораторной работы. Node.js требуется только для его сборки; для раздачи собранных файлов используется Python.

```bash
# 1. Сгенерировать демонстрационный повтор.
make data

# 2. Установить зависимости средства просмотра и выполнить сборку (требуются Node.js и npm).
make build

# 3. Запустить его по адресу http://localhost:8000.
make server
```

Без make:

```bash
python main.py --bot ParityBot --opponent HuntBot --games 10 --seed 42 --export-json web/public/data/latest.json
cd web
npm install
npm run build
cd ..
python -m http.server 8000 --directory web/dist/battleship-viewer/browser
```

В PowerShell, если `npm` блокируется политикой выполнения, замените его на `npm.cmd` (`npm.cmd install`, `npm.cmd run build`) или выполните `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

Откройте http://localhost:8000. Команда `make data` записывает демонстрационную партию ParityBot против HuntBot; чтобы просмотреть собственного бота, экспортируйте его в тот же путь:

```bash
python main.py --bot MyBot --opponent ParityBot --games 10 --seed 42 --export-json web/public/data/latest.json
```

После экспорта нового повтора выполните `make build` ещё раз, чтобы новый файл JSON попал в `web/dist`, или используйте `make dev` / `npm start`, которые напрямую раздают каталог `web/public` по адресу http://localhost:4200.

Описания пяти этапов с подсказками лежат в `web/src/app/lab-stages.ts`; их же показывает лента этапов в просмотрщике.

## Структура проекта

```text
battleship/
- map.py        # Point, Map
- ship.py       # Ship, validate_fleet, random_placement
- player.py     # Bot, CellState, PlayerView
- engine.py     # BattleshipGame, Fleet, ShotResult
- recorder.py   # записывает партии для повторов
- exporter.py   # сохраняет повтор в формате JSON
- simulator.py  # play_series — статистика серии
- bots/         # эталонные боты, шаблон my_bot.py и боты студентов
web/            # средство просмотра повторов на Angular и пять этапов лабораторной работы
main.py         # интерфейс командной строки
README.md       # этот файл
BOT_GUIDE.md   # краткое руководство по написанию бота
```

## Заметки для сопровождающих

### Стартовый вариант и учебные примеры

Репозиторий поставляется со стартовым вариантом для студентов, не содержащим готового бота в каталоге `battleship/bots/`: файл `battleship/bots/my_bot.py` предназначен для редактирования студентом, а остальные боты являются соперниками, используемыми в лабораторной работе. Примеры в [BOT_GUIDE.md](BOT_GUIDE.md) — специально подобранные учебные примеры. Не следует копировать их в `my_bot.py` распространяемого стартового варианта, а также добавлять в репозиторий другие полные решения или повторы с решениями.

### Стандартные боты

Каждый из трёх стандартных ботов содержит собственную копию цикла случайной расстановки (функции `place_ships` и `_place_ship` в модуле бота) и не импортирует `random_placement`. В `MyBot` намеренно сохранён вызов `random_placement(board, self.rng)` в одну строку как отправная точка для студента. Код расстановки намеренно дублируется, чтобы каждый стандартный бот можно было читать независимо от остальных.

### Архитектура движка

- `GamePhase` принимает одно из значений: INIT, HUNT или FINISHED. В фазе INIT `BattleshipGame` вызывает `place_ships`, при этом оба флота остаются скрытыми; затем фаза переключается в HUNT и начинается цикл выстрелов. Фаза переходит в FINISHED, когда один из флотов полностью потоплен.
- `BattleshipGame.run(first)` проверяет корректность обоих флотов, после чего запускает цикл выстрелов. При промахе ход переходит к сопернику; при попадании или потоплении корабля ход сохраняется.
- `PlayerView` предоставляет боту снимок сетки движка, поэтому бот не может её изменить.
- `_sanitize` заменяет некорректный выстрел случайной неизвестной клеткой и учитывает его в счётчике `invalid_shots`.
- `Bot` из модуля `battleship/player.py` хранит атрибуты `name`, `rng`, `last_shot` и `last_result`, предоставляет реализации `place_ships` и `choose_shot` по умолчанию и реализует метод `take_turn`: он записывает результат предыдущего выстрела в `last_result`, после чего вызывает `choose_shot`.
- `Recorder` накапливает раунды и события; `write_replay` сохраняет их в формате JSON.

### Статистика серии

`play_series` возвращает словарь (dict), в котором каждый показатель представлен списком из двух элементов по числу мест — `[bot0, bot1]` (бот может играть сам с собой):

| Ключ | Назначение |
| - | - |
| `games` | число партий |
| `bots` | имена ботов `[bot0, bot1]` |
| `wins` | число побед для каждого места |
| `win_rate` | доля побед для каждого места |
| `avg_shots_to_win` | среднее число выстрелов до победы (только для выигранных партий) |
| `avg_shots_total` | среднее число выстрелов за партию |
| `invalid_shots` | некорректные выстрелы, заменённые движком |

### Архитектура средства просмотра

- `web/src/app/replay-store.ts` хранит состояние повтора в виде сигналов: раунд, индекс события, выбранное место, воспроизведение и производные игровые поля. Кроме того, он вычисляет признаки выполнения пяти этапов лабораторной работы, повторно воспроизводя последовательность выстрелов.
- `web/src/app/lab-stages.ts` содержит описания и подсказки для пяти этапов.
- `web/src/app/app.html` отображает ленту этапов, панель активного этапа и содержимое, зависящее от этапа.
- `board-view/` отображает одно игровое поле, включая клетки известной воды со штриховкой.
- `web/dist/battleship-viewer/browser` — каталог с результатами сборки средства просмотра; файлы в него записывает команда `npm run build`.

### Ручные проверки

Репозиторий не содержит автоматизированного набора тестов. Проверяйте изменения так:

```bash
# Синтаксис и импорты (всегда доступно, без зависимостей).
python3 -m compileall -q battleship main.py
# Короткая серия.
python3 main.py --bot ParityBot --opponent HuntBot --games 10 --seed 42
# Собрать приложение просмотра на Angular.
make build
# Необязательно: стиль Python, если установлен ruff.
ruff check .
```

### `MyBot`

Пользовательский бот в файле `battleship/bots/my_bot.py` (класс `MyBot`). Использует расстановку с тепловой картой плотности (`_placement_heatmap`) и балансом чётности для однопалубников, а при стрельбе совмещает вероятностную тепловую карту, фильтрацию по чётности и направленное добивание раненых кораблей.

Запуск проверки:

```powershell
python main.py --bot MyBot --games 100 --seed 42