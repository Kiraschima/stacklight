# UTM-разметка Stacklight

**Важно:** все ссылки ниже — **будущие**. Домен `stacklight.by` ещё не зарегистрирован, сайт не открыт. Не публикуйте эти адреса, пока не заработают DNS, SSL и сам сайт. До запуска в постах используйте «Скоро выйдет» и Telegram `t.me/stachkligh`.

## 1. Схема

```text
https://stacklight.by/<путь>?utm_source=<площадка>&utm_medium=<тип>&utm_campaign=<кампания>&utm_content=<размещение>
```

**Правила:**

- Только нижний регистр: `telegram`, а не `Telegram`.
- Только латиница, цифры и подчёркивания. Без пробелов, кириллицы и `%`.
- `utm_source` — площадка. `utm_medium` — тип трафика. `utm_campaign` — тема или серия. `utm_content` — конкретный пост, слайд, сторис или выпуск.
- `utm_content` можно не ставить, но для контентных площадок лучше ставить: так видно, какой ролик или пост дал переход.
- Не менять название кампании после публикации. Для нового варианта меняйте `utm_content`, а не `utm_campaign`.
- UTM — только для внешних ссылок на сайт. Внутренние ссылки сайта, ссылки на Telegram и ссылки внутри одного поста не размечайте.
- Не добавлять в URL имена, email, телефоны и другие персональные данные.
- Не использовать сокращатели, которые скрывают конечный адрес.

## 2. Площадки и типы трафика

| Площадка | `utm_source` | `utm_medium` | Комментарий |
| --- | --- | --- | --- |
| Telegram | `telegram` | `social` | Посты и закреп канала |
| TikTok | `tiktok` | `social` | Переход из профиля или описания |
| VK | `vk` | `social` | Посты, карусели, клипы, опросы |
| Дзен | `dzen` | `article` | Статьи и короткие посты |
| Instagram | `instagram` | `social` | Reels, сторис, шапка профиля |
| Подкаст | `podcast` | `podcast` | Show notes, описание выпуска |
| Медиа | `media` | `article` | Колонка или упоминание в статье |
| Рассылка | `newsletter` | `email` | Письма и дайджест |

## 3. Кампании по площадкам

| Площадка | Кампании | Для чего |
| --- | --- | --- |
| Telegram | `tg_launch`, `tg_stack_weekly`, `tg_price_check`, `tg_quiz`, `tg_trust` | Запуск, стек недели, разбор цены, квиз, редакционная политика |
| TikTok | `tt_compare`, `tt_free`, `tt_quiz`, `tt_stack`, `tt_price_check` | Сравнения, бесплатные тарифы, подбор, стеки, цена |
| VK | `vk_5q`, `vk_stack`, `vk_trust`, `vk_quiz`, `vk_launch` | Пять вопросов, стек, доверие, квиз, запуск |
| Дзен | `dzen_choose`, `dzen_price`, `dzen_free`, `dzen_support`, `dzen_launch` | Выбор инструмента, цена, бесплатное, поддержка, запуск |
| Instagram | `ig_compare`, `ig_free`, `ig_price`, `ig_quiz`, `ig_stack`, `ig_launch` | Сравнения, бесплатное, цена, квиз, стеки, запуск |
| Подкаст | `podcast_choose` | Выбор инструмента и методика |
| Медиа | `media_choose` | Колонка или упоминание |
| Рассылка | `newsletter_free`, `newsletter_launch` | Бесплатные тарифы, запуск |

**Логика названий:** `<площадка>_<тема>`. Префикс площадки помогает не смешивать кампании, даже если ссылку перепечатали без `utm_source`. Тема должна быть понятна через месяц: `tg_stack_weekly` лучше, чем `post_17`.

## 4. Десять будущих ссылок

> **Не публиковать до запуска.** Проверьте путь, редирект и сохранение параметров после открытия сайта.

| № | Канал | Будущая ссылка | Куда ведёт |
| --- | --- | --- | --- |
| 1 | Telegram, пост запуска | `https://stacklight.by/?utm_source=telegram&utm_medium=social&utm_campaign=tg_launch&utm_content=launch_post` | Главная |
| 2 | Telegram, стек недели | `https://stacklight.by/guides/ai-stek-frilansera.html?utm_source=telegram&utm_medium=social&utm_campaign=tg_stack_weekly&utm_content=post_01` | Гайд «AI-стек фрилансера» |
| 3 | TikTok, сравнение | `https://stacklight.by/comparisons/chatgpt-vs-claude.html?utm_source=tiktok&utm_medium=social&utm_campaign=tt_compare&utm_content=video_01` | Сравнение ChatGPT и Claude |
| 4 | TikTok, бесплатные тарифы | `https://stacklight.by/free.html?utm_source=tiktok&utm_medium=social&utm_campaign=tt_free&utm_content=video_02` | Подборка бесплатных инструментов |
| 5 | TikTok, квиз | `https://stacklight.by/quiz.html?utm_source=tiktok&utm_medium=social&utm_campaign=tt_quiz&utm_content=video_03` | Квиз по задачам |
| 6 | VK, карусель | `https://stacklight.by/quiz.html?utm_source=vk&utm_medium=social&utm_campaign=vk_5q&utm_content=carousel_01` | Квиз по задачам |
| 7 | VK, стек | `https://stacklight.by/stacks/freelancer.html?utm_source=vk&utm_medium=social&utm_campaign=vk_stack&utm_content=post_02` | Стек фрилансера |
| 8 | Дзен, статья | `https://stacklight.by/guides/luchshie-ai-instrumenty-dlya-malogo-biznesa.html?utm_source=dzen&utm_medium=article&utm_campaign=dzen_choose&utm_content=article_footer` | Гайд для малого бизнеса |
| 9 | Instagram, Reels | `https://stacklight.by/calculator.html?utm_source=instagram&utm_medium=social&utm_campaign=ig_price&utm_content=reels_02` | Калькулятор экономии |
| 10 | Instagram, сторис | `https://stacklight.by/quiz.html?utm_source=instagram&utm_medium=social&utm_campaign=ig_quiz&utm_content=stories_link` | Квиз по задачам |

## 5. Как выбрать ссылку под пост

| Задача поста | Куда вести | Пример кампании |
| --- | --- | --- |
| Показать, как устроен каталог | `https://stacklight.by/tools/` | `tg_launch` |
| Помочь выбрать под задачу | `https://stacklight.by/quiz.html` | `vk_quiz` / `tt_quiz` |
| Сравнить два инструмента | `https://stacklight.by/comparisons/chatgpt-vs-claude.html` | `tt_compare` |
| Показать бесплатные варианты | `https://stacklight.by/free.html` | `tt_free` / `ig_free` |
| Посчитать пользу | `https://stacklight.by/calculator.html` | `ig_price` |
| Показать готовый стек | `https://stacklight.by/stacks/freelancer.html` | `tg_stack_weekly` |
| Дать длинный разбор | `https://stacklight.by/guides/ai-stek-frilansera.html` | `dzen_choose` |
| Объяснить методику | `https://stacklight.by/methodology.html` | `podcast` / `media` |

Правило: **одна ссылка — одна задача**. Не ведите все посты на главную. Если пост про цену, ведите на калькулятор или разбор цены, а не на общий каталог.

## 6. Примеры для других каналов

### Подкаст

```text
https://stacklight.by/methodology.html?utm_source=podcast&utm_medium=podcast&utm_campaign=podcast_choose&utm_content=episode_notes
```

### Медиа

```text
https://stacklight.by/comparisons/chatgpt-vs-claude.html?utm_source=media&utm_medium=article&utm_campaign=media_choose&utm_content=column_footer
```

### Рассылка

```text
https://stacklight.by/free.html?utm_source=newsletter&utm_medium=email&utm_campaign=newsletter_free&utm_content=issue_01
```

### Закреп Telegram

```text
https://stacklight.by/quiz.html?utm_source=telegram&utm_medium=social&utm_campaign=tg_quiz&utm_content=pinned_message
```

## 7. Проверка перед публикацией

- [ ] Сайт открыт, HTTPS работает, домен зарегистрирован.
- [ ] Ссылка открывается в инкогнито и ведёт на нужную страницу, а не на 404.
- [ ] После редиректа `http → https` и `www → без www` UTM-параметры сохраняются.
- [ ] В URL нет пробелов, кириллицы и верхнего регистра.
- [ ] `utm_source` и `utm_medium` взяты из таблицы выше.
- [ ] `utm_campaign` не менялся после предыдущей публикации.
- [ ] `utm_content` отличает этот пост от соседнего.
- [ ] Ссылка не ведёт напрямую на партнёрский сервис: раскрытие должно оставаться на странице Stacklight.
- [ ] В посте нет ссылки на `localhost`, staging-адрес или тестовый путь.
- [ ] После публикации проверено, что в Метрике появился источник. Если ещё нет — подождите и проверьте снова, не меняйте ссылку задним числом.

## 8. Частые ошибки

| Ошибка | Почему плохо | Как исправить |
| --- | --- | --- |
| `utm_source=Telegram` | Регистр создаёт отдельный источник | Всегда `telegram` |
| `utm_campaign=запуск` | Кириллица и нестабильная кодировка | `tg_launch` |
| UTM на внутренние ссылки | Дублирует страницы и мешает аналитике | Внутренние ссылки — чистые |
| UTM на `t.me/stachkligh` | Telegram не использует эти параметры как аналитику | Ссылка на канал — без UTM |
| Один `utm_content` на все посты | Не видно, что сработало | `post_01`, `video_02`, `stories_link` |
| Менять кампанию в середине серии | Данные разваливаются на части | Меняйте `utm_content`, не кампанию |
| Вести всё на главную | Непонятно, какой материал заинтересовал | Deep link на конкретную страницу |
| Публиковать будущую ссылку до запуска | 404 и потеря доверия | «Скоро выйдет» + Telegram |

## 9. Что делать после запуска

1. Заменить в запланированных постах будущие ссылки на рабочие.
2. Проверить 3–5 ссылок вручную: главная, квиз, стек, сравнение, бесплатные.
3. Убедиться, что цели `quiz_complete`, `affiliate_click`, `newsletter_signup` и `lead_submit` срабатывают.
4. Смотреть не только клики, но и страницы входа: может, люди приходят на сравнение, а не на главную.
5. Не переименовывать кампании задним числом. История должна оставаться читаемой.
