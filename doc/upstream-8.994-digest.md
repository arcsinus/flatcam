# Дайджест FlatCAM Beta: 8.901 (янв 2019) → 8.994 (нояб 2020)

Источник: CHANGELOG.md ветки upstream/Beta (bitbucket.org/jpcgt/flatcam),
2862 коммита, 33 автора, кодовая база 43k → 147k строк.
Составлено автоматически 03.12.2026.

## 1. Новые инструменты (Tools)

- **Gerber Editor** (весна 2019) — полноценный редактор Gerber: апертуры (Pad/Track/Region/Array), полярность LPD/LPC, режимы трассировки 45°/90°, Poligonize, Eraser, Mark Area, Buffer/Scale/Transform.
- **PDF Tool** (апр 2019) — импорт PDF в Gerber/Excellon; разбор слоёв по цветам, многопоточный рендеринг.
- **Subtract Tool** (апр 2019) — вычитание геометрии одного объекта из другого, мультипроцессинг.
- **Optimal Tool** (сен 2019) — минимальное расстояние между медными элементами → максимальный диаметр инструмента для полной изоляции.
- **Distance Tool** (сен 2019, бывш. Measurement) — расстояние + угол, snap к центрам пэдов/отверстий.
- **Minimum Distance Tool** (сен 2019) — минимальная дистанция между двумя объектами (Shift+M).
- **Rules Check Tool** (сен–окт 2019) — DRC: размер отверстий, ширина дорожек, зазоры, шелкография, sliver маски, annular ring; на multiprocessing.
- **Calibrate Tool** (окт–дек 2019) — калибровка механики ЧПУ по тестовой сверловке.
- **QRCode Tool** (окт 2019) — генерация QR-кода как Gerber-объекта, экспорт SVG/PNG.
- **Copper Thieving Tool** (окт–ноя 2019) — заполнение пустот медью (solid/dots/squares/lines), pattern plating mask, robber bar.
- **Fiducials Tool** (ноя 2019) — фидуциальные метки: медь + окна в маске, круглые/крестообразные, шахматный паттерн.
- **Corner Markers Tool** (май 2020) — угловые маркеры по bbox; кресты; генерация Excellon с отверстиями.
- **Etch Compensation Tool** (май 2020) — компенсация бокового подтравливания.
- **Align Objects Tool** (янв 2020) — совмещение Gerber/Excellon по 1–2 точкам (Alt+A).
- **Extract Drills Tool** (янв 2020) — Excellon из апертур Gerber (Alt+I).
- **Punch Gerber Tool** (янв–фев 2020) — пробивка отверстий в пэдах Gerber.
- **Invert Gerber Tool** (фев 2020) — инверсия меди.
- **Isolation Routing Tool** (май 2020) — изоляция отдельным инструментом: multi-tool, rest machining, изоляция отверстий, подбор диаметра.
- **Drilling Tool** (июнь–июль 2020) — сверление отдельным инструментом: G-code по каждому инструменту, фрезерование слотов, multi-depth.
- **GCode Editor** (июль–авг 2020) — полноценный редактор G-кода.
- **Bookmark Manager** (окт 2019) — закладки-ссылки в меню Help.

## 2. Значимые возможности существующих инструментов

- **Isolation (Gerber UI)**: V-образные инструменты (tip dia/angle → авторасчёт Cut Z), выборочная изоляция полигонов, обход области, climb/conventional.
- **NCC Tool**: переработан дважды; режимы standard/seed/lines/Combo; rest machining; area selection; загрузка из Tools DB.
- **Paint Tool**: мультиполигонная покраска кликами, Combo-метод, laser-режим, перестановка инструментов.
- **Panelize**: переписан — быстрый, многопоточный, multi-tool/multi-geo, оптимизация путей.
- **Cutout Tool**: ручные мостики по Ctrl+клик, freeform cutout с convex hull, Mouse Bites, thin gaps, мультипоточность.
- **Transform Tool**: Buffer (смещение геометрии/апертур), референс-точки.
- **SolderPaste Tool**: мультитул-диспенсинг пасты, генерация G-code.
- **Film Tool**: экспорт PDF/PNG, настройка DPI.
- **Geometry UI**: merge инструментов, reordering drag&drop, цвет на инструмент, Exclusion Areas.
- **CNCJob UI**: аннотации траекторий, виды плота, Autolevelling (сетка/ручные точки, Voronoi/bilinear, GRBL, импорт height map).

## 3. Парсеры

- **Gerber**: полная переработка (май 2019) — геометрия в `apertures`, LPD/LPC, KiCad 5 макросы, «pen-up+pen-down = Flash», отложенная буферизация больших файлов.
- **Excellon**: новая структура `obj.tools` (drills+slots+data); автодетект форматов (DipTrace, Eagle, Altium, Sprint Layout); header-less файлы; repeat-блоки; G85 для слотов.
- **DXF**: новый ezdxf (ellipse, B-splines); слияние смежных линий; импорт как Gerber/Geometry.
- **SVG**: виртуальные юниты, Close, одиночные линии, ≥10 шагов аппроксимации дуг.
- **HPGL/HPGL2**: новый импорт (дек 2019).

## 4. G-code / CNCJob / препроцессоры

- Postprocessor → preprocessors; End Move X,Y; Toolchange X,Y/Z; Fast Retract/Plunge; multi-depth; End Z.
- Новые препроцессоры: HPGL, Marlin (laser), GRBL laser, Z_laser, Repetier, ISEL, BERTA, Roland MDX-20 и др.
- Оптимизация пути: Rtree, TSA, OR-Tools Basic, OR-Tools metaheuristics.
- Exclusion zones в G-code; ускорение отображения G-code в сотни раз; Windows line-endings.

## 5. UI/UX

- UI редакторов в отдельных классах; блокировка Project при редактировании.
- Preferences: категории, Apply/Save/Close, индикация несохранённого, precision на всё приложение.
- Тёмная тема, настраиваемые цвета объектов, HDPI/4K, layout'ы standard/compact/minimal.
- Статус-бар: кликабельные иконки, HUD на канвасе (Shift+H).
- Горячие клавиши: J (Jump To), V (zoom fit), Q (единицы), T, Esc, 1/2/3, Alt+1/2/3, F5, Ctrl+P, Ctrl+G, G, Space.
- i18n на gettext (март 2019); переводы: Romanian, German, French, Spanish, **Russian**, Brazilian-PT, Italian, Turkish.
- Splash screen, sys tray, detachable tabs, drag&drop, автосохранение проекта, печать в PDF, Tcl Shell с автодополнением.

## 6. Архитектура / инфраструктура

- Multiprocessing-пул (½ CPU), распараллелены Rules Check, Subtract, NCC/Paint, загрузка Gerber.
- Tools Database (.FlatDB, QTreeWidget); автоподбор инструментов; админ-режим.
- Проекты: LZMA-сжатие, Recent Projects, автосохранение по таймеру.
- Рефакторинг в пакеты: appObjects, appParsers, appTools, appGUI; FlatCAMApp разгружен.
- Два графических движка: OpenGL (VisPy) и Legacy 2D (Matplotlib).
- Windows-ассоциации, единственный инстанс, headless-режим, cx_freeze-инсталляторы.
- GRBL-сендер (pyserial): подключение к контроллеру, отправка G-code, probing.

## 7. RELEASE-версии

| Версия | Дата | | Версия | Дата |
|---|---|---|---|---|
| 8.913 | 13.04.2019 | | 8.94 | 17.08.2019 |
| 8.914 | 23.04.2019 | | 8.95 | 17.08.2019 |
| 8.915 | 01.05.2019 | | 8.96 | 23.08.2019 |
| 8.916 | 10.05.2019 | | 8.97 | 27.09.2019 |
| 8.917 | 22.05.2019 | | 8.98 | 18.10.2019 |
| 8.918 | 11.06.2019 | | 8.99 | 15.12.2019 |
| 8.919 | 23.06.2019 | | 8.991 | 28.12.2019 |
| 8.92 (=8.920) | 31.07.2019 | | 8.992 | 02.05.2020 |
| 8.93 | 10.08.2019 | | 8.993 | 05.06.2020 |
|  |  | | **8.994** | **07.11.2020** |

После 8.994 (11.2020 → 02.2022) — только комьюнити-фиксы: Python 3.10 compat (12.2021),
ezdxf Vector alias (08.2021), DXF import fix, TclCommand fixes, Linux crash fix.
