# Sirius-D42-Lab
Siemens Sirius D42 ECU reverse engineering, calibration analysis, firmware comparison and interactive visualization tools for Chevrolet Lacetti.

Исследование калибровок **Chevrolet Lacetti 1.4 (3BHL) и 1.6 MT (3BSN)**. В репозитории — интерактивные отчёты, разметка карт, анализ кода C166, сравнения заводских и тюнинговых калибровок и воспроизводимые стендовые эксперименты.

## Бинарные калибровки

Каждый BIN — **блок 32 КиБ** (32 768 байт), соответствующий диапазону `0x8000–0xFFFF` полного образа. Это не полная прошивка 512 КиБ. [Контрольные суммы SHA-256](binaries/SHA256SUMS).

| Скачать BIN | Содержание |
|---|---|
| [3BHL · 1.4 · сток](binaries/3BHL_Lacetti_1.4_STOCK_32K.bin) | Заводская калибровка 1.4 |
| [3BSN · 1.6 MT · сток](binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin) | Заводская калибровка 1.6 MT |
| [3BSN · C4 · стендовый эксперимент](binaries/3BSN_C4_EDDA_BENCH_ONLY_32K.bin) | База Paulus V2 E2 noEGR, экспериментальная EDDA. Не испытан на ЭБУ или двигателе. [Методика](experiments/C/README.txt) |

## Открыть атлас

1. [Скачайте ZIP](https://github.com/topsecret08/Sirius-D42-Lab/archive/refs/heads/main.zip) и распакуйте его.
2. Откройте **`experiments/C/3BSN_Atlas_C.html`** в браузере. Интернет и запуск сервера не нужны. GitHub показывает HTML как исходный текст.
3. Выберите две версии и карту. Нажмите на ячейку, чтобы увидеть профиль, адрес и оба значения. В режиме разницы вторая версия пересчитывается на сетку первой.

| Что посмотреть | Материалы |
|---|---|
| Версии A, B, C0, C4 и сравнения с Paulus и ADACT | [Атлас C](experiments/C/3BSN_Atlas_C.html) · [Атлас B](experiments/B/3BSN_Atlas_B.html) |
| Заводские 1.4 и 1.6 | [Интерактивное сравнение](comparisons/stock/3BHL_vs_3BSN.html) · [398 таблиц](comparisons/stock/maps.csv) · [Оси](comparisons/stock/axes.csv) |
| Тюнинг 1.4 | [Сравнение 3BHL](comparisons/3BHL/3BHL_compare.html) · [CSV и SHA-256](comparisons/3BHL/) |
| Тюнинг 1.6 | [Сравнение 3BSN](comparisons/3BSN/3BSN_compare.html) · [CSV и SHA-256](comparisons/3BSN/) |
| Первичный разбор | [3BHL](data/3BHL/) · [3BSN](data/3BSN/) · [Логика вызовов](data/3BHL/3BHL_logic.html) |
| Разметка ASAP2 | [3BHL.a2l](a2l/3BHL.a2l) · [3BSN.a2l](a2l/3BSN.a2l) |
| Проверка гипотез | [Методика и ограничения](docs/analysis.md) · [Инструменты](tools/) |

## Основные результаты

- У двух исследованных образов совпадают байты `0x10000–0x7FFFF`. Из 32 768 байт блока калибровок отличаются 12 158. Первые 32 КиБ образа 3BSN заполнены `FF`.
- По вызовам функций найдены 390 таблиц. С учётом дополнительных ветвей — 398. Из них у 173 меняются данные и оси, у 75 — только данные, у 23 — только оси, 127 совпадают.
- Варианты ADACT MOD9 E3 и E3 98 различаются в 963 байтах, из них 893 приходятся на `ADA0`, `AE90`, `AF80`, `B070`. Связь с октановым вариантом подтверждается сравнением; перевод RAW в градусы пока не установлен.
- **C4 — изменение коэффициента EDDA, не измеренный прирост мощности.** Стендовых замеров двигателя нет. Материалы не подтверждают пригодность к записи, экологический класс или работу конкретного оборудования.

## Инструменты

Python 3.10+, без внешних пакетов. Запуск из корня проекта. Укажите собственные входные файлы. Программы не подключаются к автомобилю и не перезаписывают существующие результаты.

```bash
# Поиск по коду — только полные образы 512 КиБ
python tools/discover.py 3BSN.bin discovered.csv

# Извлечение 398 таблиц по каталогу — образ 512 КиБ или блок 32 КиБ
python tools/lab.py decode binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin maps.json

# Пересборка интерфейса из шаблона и набора данных атласа C
python tools/lab.py atlas atlas.html
```

### Восстановление экспериментов

Для A и B можно использовать опубликованный сток 3BSN. Для воспроизведения C0 и C4 из разниц нужен исходный блок Paulus. Инструмент проверяет SHA-256 входного блока, исходные байты разницы, контрольное поле и SHA-256 результата. Для B сначала воспроизводится A.

| Версия | Вход | Материалы |
|---|---|---|
| A | Заводской 3BSN | [Разницы пар Paulus на заводской базе](experiments/A/) |
| B | Заводской 3BSN | [40 ячеек EDDA относительно A](experiments/B/) |
| C0 | Paulus V2 E2 noEGR | [Среднее EDDA Paulus и ADACT MOD9 E3](experiments/C/EDDA_C.csv) |
| C4 | Paulus V2 E2 noEGR | [40 узлов с поправкой и 15 переходных](experiments/C/README.txt) |

```bash
python tools/lab.py restore A binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin A.bin
python tools/lab.py restore B binaries/3BSN_Lacetti_1.6_MT_STOCK_32K.bin B.bin
python tools/lab.py restore C0 Paulus__Racing_2010_3BSN_V2_E2_noEGR.bin C0.bin
python tools/lab.py restore C4 Paulus__Racing_2010_3BSN_V2_E2_noEGR.bin C4.bin
```

CSV: UTF-8, разделитель `;`. Разметка A2L реконструирована по данным образов, не получена от изготовителя. Обозначения прошивок и комплектаций взяты из имён файлов и доступных идентификаторов.
