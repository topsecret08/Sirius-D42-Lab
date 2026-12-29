# Sirius-D42-Lab

Исследование калибровок **Chevrolet Lacetti 1.4 (3BHL) и 1.6 MT (3BSN)** для Siemens Sirius D42: анализ карт, прошивок, логики C166, сравнение заводских и экспериментальных вариантов.

[![Validate repository](https://github.com/topsecret08/Sirius-D42-Lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/topsecret08/Sirius-D42-Lab/actions/workflows/ci.yml)
[![Deploy dashboard](https://github.com/topsecret08/Sirius-D42-Lab/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/topsecret08/Sirius-D42-Lab/actions/workflows/pages.yml)

## Интерактивные панели

- **[Все прошивки · интерактивное сравнение](https://topsecret08.github.io/Sirius-D42-Lab/compare.html)** — выбор любых двух блоков A/B из 26: 11 блоков 3BHL 1.4 (включая `3BHL main noEGR E2` с автомобиля) и 15 блоков 3BSN 1.6 MT (включая стендовые A/B/C0/C4); можно сравнивать 3BHL с 3BSN. Все 398 карт, Δ RAW/%, обе сетки, интерполяция при разных осях, список затронутых карт, паспорта SHA-256/CRC и экспорт CSV.
- **[3BSN · EDDA explorer](https://topsecret08.github.io/Sirius-D42-Lab/)** — 240 точек EDDA, сравнения C4/C0, C0/Paulus, C4/Paulus и C4/ADACT, RAW-значения и адреса BIN.
- **[3BHL · сток и прошивка с авто](https://topsecret08.github.io/Sirius-D42-Lab/3bhl.html)** — пресет страницы сравнения: `3BHL main noEGR E2` против стока 3BHL.

[Набор данных сравнения](comparisons/variants.json) · [CSV EDDA](experiments/C/EDDA_C.csv) · [CSV изменённых карт 3BHL](comparisons/3BHL/noEGR_E2_vs_stock_maps.csv) · [CSV изменённых байтов 3BHL](comparisons/3BHL/noEGR_E2_bytes.csv) · [методика](docs/analysis.md)

Для первой публикации один раз включите GitHub Pages в настройках репозитория (инструкция: [docs/deployment.md](docs/deployment.md)), затем запустите workflow **Deploy interactive dashboard**.

![Тепловая карта EDDA: C4 относительно C0](assets/edda-preview.svg)

*Статичное превью для GitHub README. Интерактивная версия доступна по ссылке выше после публикации Pages.*

> **Важно:** A/B/C0/C4 — исследовательские стендовые варианты 3BSN. C4 не испытан на ЭБУ или двигателе. `3BHL main noEGR E2` снят с автомобиля и не проверен на стенде. Расчётные изменения RAW не доказывают прирост мощности, безопасность по смеси или отсутствие детонации. Это не готовые дорожные калибровки.

## Содержание репозитория

| Раздел | Содержание |
|---|---|
| [Бинарные блоки](binaries/) | 32 KiB блоки 3BHL stock, 3BHL main noEGR E2, 3BSN stock и 3BSN C4; [SHA-256](binaries/SHA256SUMS) |
| [Сравнение 3BHL](comparisons/3BHL/) | Сравнения калибровок, CSV и отчёт |
| [Сравнение 3BSN](comparisons/3BSN/) | Сравнения калибровок, CSV и отчёт |
| [Набор сравнения всех прошивок](comparisons/variants.json) | Производные RAW-значения 11 блоков 3BHL и 15 блоков 3BSN для страницы `site/compare.html` |
| [Сравнение stock](comparisons/stock/) | Общая разметка 398 карт, оси и визуализация |
| [A2L](a2l/) | Исследовательские ASAP2-описания 3BHL и 3BSN |
| [Данные 3BHL](data/3BHL/) · [3BSN](data/3BSN/) | Индексы, оси, RAW-значения и отчёты |
| [Эксперименты A/B/C](experiments/) | CSV различий, стендовые методики и атласы |
| [Инструменты](tools/) | Поиск таблиц C166, обход кода C166, сопоставление карт, декодирование, восстановление, атлас и страница сравнения |
| [Совместимость](docs/compatibility.md) | Матрица применимости образов, A2L и экспериментов |
| [Словарь параметров](docs/parameters.md) | Назначения, RAW-единицы и уровни уверенности |
| [Журнал экспериментов](docs/experiment-log.md) | История A/B/C0/C4 и обязательные поля будущих экспериментов |
| [Публикация панели](docs/deployment.md) | Однократная настройка GitHub Pages и запуск деплоя |
| [Методика](docs/analysis.md) | Адресация, разметка, сравнение и ограничения |
| [Перекрёстный анализ](docs/cross-analysis.md) | Какие таблицы совпадают между прошивками, и где оси не согласованы с донором |
| [Дизассемблирование](docs/disassembly.md) | Карта памяти DPP, векторы и ловушки, подпрограммы, выбор карт УОЗ и цепочка выхода |
| [Эмуляция](docs/emulation.md) | Что выполняется в openc166-sim, что не выполняется, и почему |

## Ключевые числа

| Показатель | Значение | Примечание |
|---|---:|---|
| Каталог карт | 398 | Общая расширенная разметка |
| Ячейки каталога | 12 477 | Сумма размеров карт |
| Блоков в сравнении | 11 + 15 | 3BHL 1.4 и 3BSN 1.6 MT, включая стендовые 3BSN A/B/C0/C4 |
| Характеристики в A2L 3BSN | 390 | Первоначальная редакция A2L |
| Оси в A2L 3BSN | 286 | Уникальные AXIS_PTS |
| EDDA в серии C | 240 точек | Сетка из experiments/C/EDDA_C.csv |
| Дополнительно изменено в C4 | 55 точек | 40 полных + 15 переходных |
| Проверка восстановления A/B | Успешна | Итоговые SHA-256 совпали с ожидаемыми |

## Формат и адресация

Каждый BIN в binaries/ — **32 768 байт (32 KiB)**, блок полного образа 0x8000–0xFFFF. Это не полная прошивка 512 KiB. Для tools/discover.py нужен полный образ размером 512 KiB, содержащий код C166.

Полный адрес в CSV преобразуется в смещение блока вычитанием 0x8000: например, 0xEDDA → 0x6DDA. RAW-значения представлены как U8 или U16 little-endian; физические единицы и знаковость не установлены для всех параметров.

## Инструменты

Требуется Python 3.10+ без внешних пакетов. Команды запускаются из корня репозитория.

```bash
python tools/discover.py 3BSN_full.bin discovered.csv
python tools/lab.py decode binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin maps.json
python tools/lab.py atlas atlas.html
python tools/lab.py compare compare.html
python tools/lab.py restore A binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin A.bin
python tools/lab.py restore B binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin B.bin
python tools/donor_match.py --target 3bhl:main --reference 3bhl:stock --csv donors.csv
python tools/c166_reach.py listing.txt <образ 512 КиБ> --report reach.txt   # листинг: openc166-sim disasm --base 0x00000
```

Для C0/C4 нужен точный исходный блок Paulus V2 E2 noEGR с SHA-256, указанным в tools/lab.py и experiments/C/README.txt; этого файла в репозитории нет. Набор `comparisons/variants.json` уже содержит производные RAW-таблицы; пересобрать его из локальных 32 КиБ блоков можно командой `python tools/build_variants.py --bhl-dir <папка 3BHL> --bsn-dir <папка 3BSN>`. Полные сторонние образы в репозиторий не публикуются.

## Автоматические проверки

GitHub Actions проверяет синтаксис Python, воспроизводит A/B, проверяет 398 карт и оси, сверяет опубликованный C4 BIN с CSV, проверяет распределение 240 точек EDDA, собирает атлас и общую страницу сравнения всех прошивок, а также сверяет её с опубликованным `site/compare.html`.

Локальный запуск:

```bash
python -m compileall -q tools tests
python -m unittest discover -s tests -v
```

## Ограничения

- Разметка A2L реконструирована по исследованным образам, не получена от производителя.
- discover.py использует эвристики распознавания C166; его вывод — кандидаты, а не доказательство полноты.
- Эмпирическая модель CRC16 совпала с опубликованными образцами, но не является спецификацией совместимости Siemens.
- Сравнение RAW-значений не заменяет проверку λ, детонации, УОЗ, момента, температуры и механического состояния двигателя.
- Не переносите адреса и карты на другую версию ПО только по совпадению семейства или размера блока.

Подробности: [методика](docs/analysis.md) · [совместимость](docs/compatibility.md) · [словарь параметров](docs/parameters.md) · [журнал](docs/experiment-log.md).
