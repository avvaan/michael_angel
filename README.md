# Milangel — интернет-магазин (milangel.us)

Django-магазин детского текстиля ручной работы: постельное бельё для кроваток, вязаные пледы,
всё для крещения, подушки. Сайт полностью на английском и продаёт только в США: цены в долларах,
адрес со штатом и ZIP-кодом.

**Что есть:** категории, фильтр «мальчик / девочка / унисекс», сортировка по цене, поиск, карточка
товара с фото и вариантами (размер / параметры, своя цена у каждого), корзина, оплата через Stripe
Checkout (карты, Apple Pay, Google Pay), письма о заказе, подписка на новинки (выгрузка в CSV),
«About», контакты, соцсети, форма обратной связи, текстовые страницы, мобильная вёрстка.
Всё редактируется в `/admin/`.

## Локальная разработка

```bash
brew install postgresql@17 && brew services start postgresql@17 && createdb milangel
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo          # демо-товары
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

Тесты: `.venv/bin/python manage.py test`

## Хостинг на mimi

Сайт живёт на домашнем сервере **mimi** (`ssh mimi`, пользователь `deploy`) рядом с остальными
сайтами и устроен так же: Docker Compose проект `milangel` в `/home/deploy/milangel`.

- `web` — Django + gunicorn, при старте делает `migrate`; фото товаров в томе `media`.
- `db` — PostgreSQL 17, данные в томе `pgdata`.
- `cloudflared` — Cloudflare Tunnel `milangel` → https://milangel.us и www (www перенаправляется на milangel.us).
- Настройки и секреты — `deploy/.env.prod` на сервере (в git не попадает; список — `deploy/env.prod.example`).

**Обновления:** cron каждые 3 минуты запускает `deploy/autodeploy.sh`: новый коммит в `main` на GitHub
собирается и выкатывается сам; если контейнер не стал healthy — откат на последний рабочий коммит.
Журнал: `~/milangel-deploy.log`. Пауза: `touch ~/milangel-deploy.paused`.

**Бэкапы:** каждую ночь в 04:15 `deploy/backup.sh` → `~/backups/milangel` (14 последних).
Восстановление: `bash deploy/restore.sh <файл.dump>`.

Первая установка (уже сделана):

```bash
git clone https://github.com/avvaan/michael_angel.git ~/milangel && cd ~/milangel
bash deploy/init-env.sh && nano deploy/.env.prod      # TUNNEL_TOKEN, потом Stripe и почта
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
# cron: строки из deploy/crontab.example
```

Полезное на mimi:

```bash
cd ~/milangel && docker compose ps                    # статус
docker compose logs -f web                            # логи сайта
docker compose exec web python manage.py shell        # Django shell
```

## Оплата (Stripe)

1. Stripe Dashboard → Developers → API keys → `STRIPE_SECRET_KEY` (сначала `sk_test_…`).
2. Developers → Webhooks → endpoint `https://milangel.us/stripe/webhook/`, события
   `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.expired`.
   Signing secret → `STRIPE_WEBHOOK_SECRET`.
3. Settings → Payment methods: включить Apple Pay и Google Pay; в Apple Pay добавить домен milangel.us.
4. Ключи вписать в `deploy/.env.prod` на mimi и выполнить `docker compose up -d`.
5. Тестовая карта: `4242 4242 4242 4242`, любая будущая дата, любой CVC.

## SEO

- Для каждой категории, товара и страницы в админке есть SEO title / SEO description; пустые берутся из названия и описания.
- Canonical-ссылки на https://milangel.us, фильтры и сортировка не плодят дубли; поиск, корзина и оформление закрыты `noindex`.
- Open Graph и Twitter-карточки; картинка по умолчанию `static/img/og-default.png`, свою можно загрузить в «Site settings → SEO & analytics».
- Разметка schema.org (JSON-LD): Organization, WebSite с поиском, Product с ценой, наличием, доставкой и возвратом, BreadcrumbList, ItemList.
- `/sitemap.xml`, `/robots.txt`, фид Google Merchant Center `/feeds/google-merchant.xml` (только товары с фото).
- В «Site settings» вставляются коды Google Search Console, Bing Webmaster и ID Google Analytics 4.

После запуска: добавить сайт в Google Search Console и Bing Webmaster, отправить
`https://milangel.us/sitemap.xml`, в Google Merchant Center подключить фид.

## Структура

```
apps/catalog   категории, товары, фото, варианты; фильтры, сортировка, поиск
apps/cart      корзина в сессии
apps/orders    оформление, Stripe Checkout, вебхук, письма
apps/pages     главная, About, страницы, подписка, обратная связь, настройки сайта, SEO
templates/     шаблоны;  static/  CSS, JS, иконки
deploy/        Docker-окружение для mimi: автодеплой, бэкап, восстановление, healthcheck
```
