# TikTok-ролики Stacklight

Предзапусковая серия: 1080×1920, 30 fps. Сайт ещё не запущен, поэтому в
роликах и на обложках нет домена — только «Скоро выйдет» и TikTok-ник
`@stacklight`.

## Готовые файлы

Основной ролик:

- `output/stacklight-tiktok-story.mp4` — 29,9 с, со звуком (голос + музыка);
- `output/stacklight-tiktok-story-silent.mp4` — без звука, для музыки из TikTok;
- `output/cover-story.png` — обложка 1080×1920.

Серия из трёх роликов:

- `output/stacklight-tri-podpiski.mp4` — 35,8 с, «Три подписки»: сколько уходит на сервисы, которыми вы не пользуетесь;
- `output/stacklight-oplata-belarus.mp4` — 34,0 с, «Оплата из Беларуси»: VPN, карта и цена в BYN;
- `output/stacklight-doverie.mp4` — 29,2 с, «Доверие»: почему каталогу можно верить;
- `output/stacklight-<slug>-silent.mp4` — версии без звука для всех трёх роликов;
- `output/cover-tri-podpiski.png`, `output/cover-oplata-belarus.png`, `output/cover-doverie.png` — обложки 1080×1920.

В `output/` лежат только финальные файлы. Промежуточные версии и кадры
не хранятся.

## Как собрать серию

```powershell
# Один ролик
python marketing/video/make_series.py --slug tri-podpiski

# Все три ролика
python marketing/video/make_series.py
```

Сценарии, реплики, тайминги и тексты сцен лежат в
`marketing/video/series-content.json`. Скрипт пишет голос, музыку и тайминги
в `audio-v2/<slug>/`, а готовые MP4 и обложки — в `output/`.

## Как собрать заново

```powershell
# 1. Текст озвучки
#    voice-lines.txt — шесть строк: интро + пять сцен.

# 2. Голос (Edge TTS, ru-RU-SvetlanaNeural, +3…+10% по фразам, 48 кГц)
python marketing/video/make_voice_v2.py

# 3. Музыка (синтез numpy, без сторонних сэмплов)
python marketing/video/make_music.py

# 4. Рендер
python marketing/video/make_video.py
```

`make_voice_v2.py` пишет `audio-v2/voice.wav` и `audio-v2/timings.json`.
`make_music.py` читает тайминг и собирает подложку под сцены.
`make_video.py` читает `timings.json`, поэтому сцены и фразы не разъезжаются.
Голос перед миксом проходит мягкий эквалайзер и компрессию, а музыка
подмешивается с боковой компрессией: во время речи она приглушается,
в паузах звучит громче.

Edge TTS оставляет в конце каждой реплики около 0,75 с тишины. Скрипт
обрезает этот хвост и оставляет только заданные паузы 0,30–0,38 с, поэтому
между фразами нет провалов. Первая строка — один вопрос с тире, без цепочки
вопросов, на каждом из которых TTS делает секундную паузу.

## Сцены

1. `story` — человек с лицом думает, какой AI выбрать и где их сравнить; камера въезжает в монитор со Stacklight.
2. `hook` — 60 инструментов, у которых есть работа.
3. `problem` — доступ, оплата, реальная цена.
4. `solution` — AI-стек, в котором видно смысл.
5. `features` — фильтры, стеки, сравнение, калькулятор.
6. `cta` — «Скоро выйдет», `@stacklight`.

## Скриншоты

`capture.py` снимает мобильные экраны с локального сервера:

```powershell
python -m http.server 4173 --directory docs
python marketing/video/capture.py
```

`shots/` и `stills/` — временные папки: они создаются заново, не коммитятся
в git и после рендера их можно удалять. Если `shots/` нет, сначала запустите
`capture.py`, иначе `make_video.py` не найдёт экраны сайта.
