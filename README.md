# Michael Angel — интернет-магазин

Django-магазин детского текстиля: постельное бельё, вязаные пледы, всё для крещения, подушки.

Продаёт только в США: цены в долларах (USD), доставка по штатам, адрес с выбором штата и ZIP-кодом.

**Что есть:** категории, фильтр «мальчик / девочка / универсальный», сортировка по цене, поиск,
карточка товара с фото и вариантами (размер / параметры, своя цена у каждого), корзина,
оформление заказа с оплатой через Stripe Checkout (карты, Apple Pay, Google Pay), письма о заказе,
подписка на новинки (выгрузка в CSV), «О нас», контакты, соцсети, форма обратной связи,
текстовые страницы (доставка, возврат, политика), мобильная вёрстка. Всё редактируется в `/admin/`.

## Локальный запуск

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # для разработки достаточно DEBUG=True и любого SECRET_KEY
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo          # демо-товары
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

Тесты: `.venv/bin/python manage.py test`

## Оплата (Stripe)

1. Stripe Dashboard → Developers → API keys → `STRIPE_SECRET_KEY` (сначала `sk_test_…`).
2. Developers → Webhooks → Add endpoint `https://<домен>/stripe/webhook/`, события
   `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.expired`.
   Signing secret → `STRIPE_WEBHOOK_SECRET`.
3. Settings → Payment methods: включить Apple Pay и Google Pay; в Apple Pay добавить домен.
4. Тестовая карта: `4242 4242 4242 4242`, любая будущая дата, любой CVC.

Локально вебхуки можно прокинуть через Stripe CLI:
`stripe listen --forward-to localhost:8000/stripe/webhook/`.

## Деплой на VPS (Ubuntu 24.04)

```bash
# на сервере под root, один раз:
curl -O https://raw.githubusercontent.com/avvaan/michael_angel/main/deploy/server_setup.sh
bash server_setup.sh example.com
nano /srv/michael_angel/app/.env          # Stripe-ключи, EMAIL_URL, SHOP_ORDER_NOTIFY_EMAIL
systemctl restart michael_angel
certbot --nginx -d example.com -d www.example.com
sudo -u shop /srv/michael_angel/venv/bin/python /srv/michael_angel/app/manage.py createsuperuser
```

Обновление после `git push`:

```bash
sudo -u shop bash /srv/michael_angel/app/deploy/deploy.sh
```

Стек на сервере: nginx → gunicorn (systemd, unix-сокет) → Django; PostgreSQL; статика через
nginx/whitenoise, загруженные фото в `/srv/michael_angel/media`.

## Структура

```
apps/catalog   категории, товары, фото, варианты; фильтры, сортировка, поиск
apps/cart      корзина в сессии
apps/orders    оформление, Stripe Checkout, вебхук, письма
apps/pages     главная, «О нас», страницы, подписка, обратная связь, настройки сайта
templates/     шаблоны;  static/  CSS и JS
deploy/        nginx, systemd, скрипты установки и обновления
```
