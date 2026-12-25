<div dir="rtl">

# رلهٔ تلگرام سورین‌فلو (Cloudflare Worker)

سروری که در ایران باشد معمولاً نمی‌تواند مستقیم به `api.telegram.org` وصل شود.
این پوشه یک Worker کلودفلر است که جلوی `api.telegram.org` می‌نشیند. چون کلودفلر
از ایران هم جواب می‌دهد، سرور به‌جای تلگرام با این Worker حرف می‌زند. Worker پیام
را عیناً به تلگرام می‌رساند و جواب را عیناً برمی‌گرداند.

این راهنما فرض می‌کند قبلاً با Cloudflare Workers کار نکرده‌اید.

## چیزهایی که لازم دارید

- یک حساب رایگان Cloudflare (اگر ندارید: cloudflare.com → Sign up).
- توکن ربات تلگرام (از BotFather) — همان چیزی که در پنل سورین‌فلو، بخش
  بکاپ، وارد می‌شود.
- شناسهٔ عددی همان ربات: قسمت قبل از <code dir="ltr">:</code> در توکن. مثلاً اگر توکن
  <code dir="ltr">123456789:AAExxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx</code> است، شناسهٔ ربات
  `123456789` است.

## روش ۱: از داشبورد (بدون خط فرمان، ساده‌ترین راه)

1. وارد `dash.cloudflare.com` شوید.
2. از منوی سمت چپ: **Workers & Pages** → **Create** → **Create Worker**.
3. یک اسم بدهید (مثلاً `sorinflow-telegram-relay`) و **Deploy** را بزنید؛
   یک Worker نمونه ساخته می‌شود.
4. روی Worker تازه‌ساز کلیک کنید و **Edit code** (یا **Quick edit**) را بزنید.
5. تمام کد داخل ادیتور را پاک کنید و کل محتوای فایل `worker.js` همین پوشه را
   جای‌گذاری کنید.
6. **Deploy** را بزنید.
7. به صفحهٔ Worker برگردید و در تب **Settings** بخش **Variables and Secrets** را باز کنید:
   - یک متغیر جدید بسازید: نام `ALLOWED_BOTS`، نوع **Text**، مقدار همان
     شناسهٔ عددی ربات (اگر چند ربات دارید، با کاما جدا کنید:
     `123456789,987654321`).
   - یک متغیر دیگر بسازید: نام `RELAY_KEY`، نوع را حتماً **Secret** بگذارید
     (نه Text)، و مقدارش را یک رشتهٔ تصادفی و بلند بگذارید — همان چیزی که
     بعداً در پنل سورین‌فلو هم وارد می‌کنید. برای ساختنش می‌توانید در ترمینال
     بزنید: `openssl rand -hex 32`
   - **Save and deploy**.
8. آدرس Worker را از بالای صفحه کپی کنید — چیزی شبیه
   `https://sorinflow-telegram-relay.<your-subdomain>.workers.dev`.

## روش ۲: با wrangler (خط فرمان)

اگر Node نصب است:

<div dir="ltr">

```bash
npm install -g wrangler      # یک‌بار، سراسری
cd deploy/telegram-relay
wrangler login                # مرورگر باز می‌شود، حساب کلودفلر را تأیید کنید
wrangler deploy                # همین که در wrangler.toml نوشته را دیپلوی می‌کند
```

</div>

بعد رمزها را دستی بگذارید (wrangler.toml عمداً هیچ رمزی ندارد):

<div dir="ltr">

```bash
wrangler secret put RELAY_KEY
# مقدار را وقتی می‌پرسد بچسبانید (پیشنهاد: openssl rand -hex 32)
```

</div>

و `ALLOWED_BOTS` را یا در `wrangler.toml` زیر <code dir="ltr">[vars]</code> بنویسید و دوباره
`wrangler deploy` بزنید، یا از داشبورد (بالا، قدم ۷) اضافه کنید.

آدرس نهایی همان چیزی است که `wrangler deploy` در خروجی چاپ می‌کند.

## تست با curl

قبل از وصل کردن به پنل، مطمئن شوید Worker درست جواب می‌دهد. جای
<code dir="ltr">&lt;WORKER&#95;URL&gt;</code>، <code dir="ltr">&lt;RELAY&#95;KEY&gt;</code> و <code dir="ltr">&lt;BOT&#95;TOKEN&gt;</code> را با مقدار واقعی عوض کنید:

<div dir="ltr">

```bash
curl -s -H "X-Relay-Key: <RELAY_KEY>" \
  "https://<WORKER_URL>/bot<BOT_TOKEN>/getMe"
```

</div>

جواب درست چیزی شبیه این است (همان چیزی که خود تلگرام برمی‌گرداند):

<div dir="ltr">

```json
{"ok":true,"result":{"id":123456789,"is_bot":true,"username":"..."}}
```

</div>

چند حالت خطا که باید ببینید تا مطمئن شوید تنظیمات درست است:

<div dir="ltr">

```bash
# بدون کلید — باید 401 با relay:"unauthorized" بدهد
curl -s -i "https://<WORKER_URL>/bot<BOT_TOKEN>/getMe"

# کلید غلط — باید همان 401 را بدهد
curl -s -i -H "X-Relay-Key: غلط" "https://<WORKER_URL>/bot<BOT_TOKEN>/getMe"

# شناسهٔ ربات در ALLOWED_BOTS نیست — باید 403 با relay:"forbidden_bot" بدهد
curl -s -i -H "X-Relay-Key: <RELAY_KEY>" "https://<WORKER_URL>/bot000000000:x/getMe"

# مسیر نامربوط — باید 404 بدهد
curl -s -i -H "X-Relay-Key: <RELAY_KEY>" "https://<WORKER_URL>/hello"
```

</div>

اگر همهٔ این‌ها همان‌طور که نوشته شد جواب دادند، Worker آماده است.

## چه چیزی در پنل/env سورین‌فلو وارد شود

در پنل، بخش بکاپ ← روش ارسال «رله» را انتخاب کنید و:

- **آدرس رله**: همان <code dir="ltr">https://&lt;WORKER&#95;URL&gt;</code> (بدون مسیر، بدون <code dir="ltr">/</code> انتهایی).
- **کلید رله**: همان مقداری که در `RELAY_KEY` گذاشتید.

یا اگر با متغیر محیطی تنظیم می‌کنید (این روی env همیشه بر پنل مقدم است):

<div dir="ltr">

```
TELEGRAM_API_BASE=https://<WORKER_URL>
TELEGRAM_RELAY_KEY=<RELAY_KEY>
```

</div>

## نگه‌داری

- برای عوض کردن `RELAY_KEY` یا `ALLOWED_BOTS`، در داشبورد Worker به **Settings** و بعد
  **Variables and Secrets** بروید، مقدار تازه را بنویسید و **Save and deploy** را بزنید. نیازی به دیپلوی
  دوبارهٔ کد نیست.
- لاگ‌های زندهٔ Worker در تب **Logs** از داشبورد همان Worker است (یا
  `wrangler tail`). توکن و کلید هرگز در این لاگ‌ها چاپ نمی‌شوند.
- این Worker فقط دو شکل مسیر را قبول می‌کند: <code dir="ltr">/bot&lt;token&gt;/&lt;method&gt;</code> و
  <code dir="ltr">/file/bot&lt;token&gt;/&lt;path&gt;</code>؛ هر مسیر دیگری ۴۰۴ می‌گیرد.

</div>
