# MapPointCore 2.5.8

Самостоятельная библиотека Python для выделения областей, построения контуров и экспорта координат. Работает локально без Qt, настольного редактора и сервера. Для использования готового редактора отдельно устанавливать ядро не нужно.

## Установка на Windows

Распакуйте архив в отдельную папку, откройте в VS Code каталог с `pyproject.toml` и перейдите в терминал. Нужен Python 3.10 или новее. Тестовая среда использовала Python 3.12. В архиве ядра готовый пакет устанавливается так.

```powershell
py -m pip install .\mappointcore-2.5.8-py3-none-any.whl
py example_core.py
```

Альтернативный вариант для любого из двух архивов — установка из исходного кода командой `py -m pip install .`. В полной сборке эта команда устанавливает только библиотеку. Для установки зависимостей редактора следуйте его README.

Для установки могут понадобиться интернет и доступ к репозиторию пакетов. Ядро использует NumPy, Pillow и SciPy. Для импорта SVG дополнительно установите CairoSVG командой `py -m pip install CairoSVG` и системную библиотеку Cairo. Экспорт SVG работает без них.

Пример создаёт новую папку `MapPoint-example-…` с картой и результатами. Откройте `region.html` для просмотра одного контура с отверстием и `all.html` для просмотра всей карты. Для проверки установленного пакета запускайте команды из другой папки, где нет исходников MapPointCore.

## Обработка своей карты

По умолчанию интерфейс, сообщения ядра и экспорт HTML используют английский язык. Для текущего процесса вызовите `mp.set_language("ru")`. В командной строке используйте `--language ru`.

В режиме всех областей защищённые линии и чёрная заливка отделяют области, но не получают ID. Для сканов чёрным считается также цвет, у которого все три канала RGB не превышают 24. В режиме выбора по цвету щелчок по чёрному вызывает ValueError. Чтобы вернуть прежний режим, передайте `exclude_black=False` в `vectorize`, `select` или их файловые варианты. В консоли используйте `--include-black`.

Поместите рядом с терминалом файл `map.png`. Первая команда обрабатывает всю карту, вторая выбирает цветную область в точке X = 80, Y = 100. Замените координаты на подходящие для вашей карты.

```powershell
py -m MapPointCore map.png all.svg
py -m MapPointCore map.png area.json --at 80 100
py -m MapPointCore map.png area.html --at 80 100 --mode color --language ru
```

Для штриховки укажите `--mode hatch`. Ключ `--force` позволяет заменить ранее созданный результат. Входной файл команда не перезаписывает. Вывод поддерживает расширения `.json`, `.svg`, `.js` и `.html`.

## Вызов из Python

```python
import MapPointCore as mp

region = mp.select_file("map.png", 80, 100, rgb=36, repair=1, spacing=12)
rings = mp.extract_contour_points(region.contours, 0)
for ring in rings:
    print(len(ring), ring[:3])
mp.save(region, "region.svg")

whole = mp.vectorize_file("map.png", colors=16, max_dimension=1600)
component = mp.pick(whole, 80, 100)
if component is not None:
    text, count = mp.format_coordinates(whole, component, fmt="json")
    print(count, text[:120])
mp.save(whole, "map.html")
```

Начало координат находится в левом верхнем углу оригинала. X растёт вправо, Y вниз. Для клика нужны целые координаты непрозрачного пикселя. При неверном выборе обработайте исключение `ValueError`. Каждый элемент `contours` хранит `points`, `component_id`, `closed` и признак отверстия `is_hole`. Сохраняйте кольца раздельно. `save` перезаписывает указанный файл, поэтому задавайте новый путь для результата.

| Задача | Вызов и параметры |
|---|---|
| Повторные запросы к одной карте | `im = mp.load_image(path)`, затем `mp.select(im.pixels, x, y)` или `mp.vectorize(im.pixels)`. Массив RGBA имеет тип uint8 и форму H × W × 4. |
| Выбор фрагмента | `rgb` задаёт допуск по цвету, `repair` управляет закрытием разрывов, `protect` защищает границы, `clean` включает фильтр текста, `spacing` ограничивает расстояние между вершинами. |
| Вся карта | `ignore_text` управляет фильтром надписей. `max_dimension=0` сохраняет полное разрешение анализа и увеличивает расход памяти. Площади в `areas` измеряются в пикселях сетки анализа. |
| Объединение | `mp.merge_components(whole, a, b)` возвращает новый результат. Для последовательных кликов передайте `union=region.component_labels == 0` при следующем выборе на той же карте. |
| Положение и масштаб | `mp.transform_contours(region.contours, dx=10, dy=-5, scale=2)` возвращает копию списка контуров. |
| Язык | `mp.set_language("ru")`, `"en"` или `"de"` меняет общий язык сообщений и HTML для процесса. |

## English

Black ink is excluded by default. Use `--include-black` or `exclude_black=False` to include it. Install the wheel with Python 3.10+ and run `py example_core.py`. The demo creates its own sample map and a new output directory. Use the Python or command-line examples above with a local image. Coordinates are original image pixels measured from the top left. Omit `--at` to trace the entire map. SVG input requires CairoSVG and native Cairo. The desktop editor is optional.

## Deutsch

Schwarz wird standardmäßig ausgeschlossen. Mit `--include-black` oder `exclude_black=False` können Sie es wieder einbeziehen. Installieren Sie das Wheel mit Python 3.10 oder höher. `py example_core.py` erstellt eine Beispielkarte und ein neues Ausgabeverzeichnis. Die Koordinaten beziehen sich auf das Originalbild und beginnen links oben. Ohne `--at` wird die gesamte Karte verarbeitet. Der SVG-Import benötigt CairoSVG und die Systembibliothek Cairo. Der Desktop-Editor ist optional.

## Лицензия · License · Lizenz

Действует соглашение MapPoint 2.5 в файле LICENSE. Бесплатно для личных некоммерческих и учебных целей. Включение в другой продукт и распространение требуют предварительного письменного разрешения автора с учётом исключений раздела 5. Условия сторонних компонентов приведены в THIRD_PARTY_NOTICES.md.

Free for personal non-commercial and educational use. Other uses require prior written permission, subject to section 5. See LICENSE and THIRD_PARTY_NOTICES.md.

Kostenlos für private, nicht kommerzielle Zwecke und Bildungszwecke. Für andere Zwecke ist vorbehaltlich Abschnitt 5 eine vorherige schriftliche Erlaubnis erforderlich. Siehe LICENSE und THIRD_PARTY_NOTICES.md.
