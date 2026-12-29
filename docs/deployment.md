# Публикация интерактивных панелей

Панели собираются из статических HTML-файлов и CSV эксперимента EDDA. Серверной части, внешних библиотек и API-ключей нет. Данные сравнения всех прошивок встроены в `site/compare.html` и не требуют отдельной загрузки.

## Однократная настройка GitHub Pages

1. Откройте [Settings → Pages](https://github.com/topsecret08/Sirius-D42-Lab/settings/pages) репозитория.
2. В разделе **Build and deployment** выберите **Source: GitHub Actions**.
3. Сохраните настройку.
4. Откройте вкладку **Actions**, выберите **Deploy interactive dashboard** и нажмите **Run workflow** для ветки main.

После успешного выполнения доступны страницы:

- https://topsecret08.github.io/Sirius-D42-Lab/ — EDDA explorer 3BSN;
- https://topsecret08.github.io/Sirius-D42-Lab/compare.html — сравнение любых двух прошивок A/B, включая 3BHL против 3BSN;
- https://topsecret08.github.io/Sirius-D42-Lab/3bhl.html — редирект на пресет `3BHL`: сток → `main noEGR E2`.

## Почему нужна ручная настройка

В момент подготовки изменений Pages в репозитории ещё не был включён. Workflow использует официальный actions/configure-pages и обычный GITHUB_TOKEN. Этот токен имеет pages:write для деплоя, но не имеет административного разрешения, необходимого для самостоятельного включения Pages в настройках репозитория.

Для автоматического включения потребовался бы отдельный PAT или GitHub App с административными разрешениями. В проекте не добавляются такие секреты и не запрашиваются избыточные права — безопаснее один раз выбрать GitHub Actions в Settings → Pages.

## Что публикуется

Workflow копирует только:
- site/index.html → _site/index.html;
- site/compare.html → _site/compare.html (данные 11 блоков 3BHL и 15 блоков 3BSN встроены в HTML);
- site/3bhl.html → _site/3bhl.html (редирект на пресет сравнения);
- experiments/C/EDDA_C.csv → _site/data/EDDA_C.csv.

Прочие исходники, бинарные блоки, карты калибровок и другие данные не копируются в сайт отдельно. Страница сравнения ссылается на `comparisons/variants.json`, бинарный блок 3BHL и документы репозитория через публичные ссылки.
