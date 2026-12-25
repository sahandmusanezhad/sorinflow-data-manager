<div dir="rtl">

# نصب و راه‌اندازی

این صفحه دو راه دارد. راه اول برنامه را با دادهٔ ساختگی روی رایانهٔ خودتان بالا می‌آورد تا آن را ببینید و امتحان کنید. راه دوم برای دفتر واقعی است: روی یک سرور، با نام و رمزهای خودتان.

- [راه اول: دیدن برنامه با دادهٔ نمونه](#راه-اول-دیدن-برنامه-با-دادهٔ-نمونه)
- [راه دوم: نصب برای دفتر](#راه-دوم-نصب-برای-دفتر)
- [کارهای هرروزه](#کارهای-هرروزه)
- [اگر بالا نیامد](#اگر-بالا-نیامد)
- [قدم بعدی](#قدم-بعدی)

## راه اول: دیدن برنامه با دادهٔ نمونه

فقط دو چیز لازم دارید: [Git](https://git-scm.com/downloads) و [Docker](https://docs.docker.com/get-docker/). پایتون، پایگاه داده و مرورگر داخل Docker هستند. این سه خط را در ترمینال بزنید:

<div dir="ltr">

```bash
git clone https://github.com/sahandmusanezhad/sorinflow-data-manager.git
cd sorinflow-data-manager
scripts/local_up.sh
```

</div>

بار اول باید حدود ۲٫۷ گیگابایت دانلود شود، پس کمی صبر کنید. دفعه‌های بعد حدود یک دقیقه طول می‌کشد. بعد [localhost:8000/dashboard](http://localhost:8000/dashboard/) را باز کنید و وارد شوید. رمز همهٔ حساب‌های نمونه `local-pass-1234` است.

| نام کاربری | این حساب کیست |
|---|---|
| `owner` | مدیر دفتر. همه‌چیز را می‌بیند و کارمندها را اضافه و کم می‌کند. |
| `manager1` | کارمندی که همهٔ بخش‌ها برایش باز است |
| `agent1` و `agent2` | مشاورهایی که فقط املاک، CRM و آمار را دارند |
| `root` | برنامه‌نویس |

همهٔ آگهی‌ها، آدم‌ها و شماره‌ها ساختگی‌اند. برنامه هم خودش سراغ دیوار نمی‌رود و فقط از همین رایانه باز می‌شود. برای خاموش کردن:

<div dir="ltr">

```bash
docker compose -f docker-compose.local.yml down
```

</div>

اگر آخر این دستور <code dir="ltr">-v</code> بگذارید، دادهٔ نمونه هم پاک می‌شود.

## راه دوم: نصب برای دفتر

یک سرور لینوکس با Docker و یک دامنه لازم دارید که به آدرس سرور اشاره کند. بهتر است سرور ۸ گیگابایت حافظه داشته باشد، چون برنامه برای گرفتن آگهی‌ها یک مرورگر کامل باز می‌کند.

**۱. کد را بگیرید و فایل تنظیمات را بسازید:**

<div dir="ltr">

```bash
git clone https://github.com/sahandmusanezhad/sorinflow-data-manager.git
cd sorinflow-data-manager
cp .env.example .env
```

</div>

**۲. رمزها را بسازید.** این دستور برای هرکدام یک رمز تصادفی تازه می‌نویسد. قبل از زدنش، `panel.example.com` را با دامنهٔ خودتان عوض کنید:

<div dir="ltr">

```bash
sed -i \
  -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(openssl rand -hex 24)|" \
  -e "s|^REDIS_PASSWORD=.*|REDIS_PASSWORD=$(openssl rand -hex 24)|" \
  -e "s|^SECRET_KEY=.*|SECRET_KEY=$(openssl rand -hex 32)|" \
  -e "s|^DOMAIN=.*|DOMAIN=panel.example.com|" \
  -e "s|^API_KEY=.*|API_KEY=|" .env
echo "SUPER_ADMIN_PASSWORD=$(openssl rand -hex 12)" >> .env
chmod 600 .env
```

</div>

**۳. فایل `docker-compose.override.yml` را** کنار `docker-compose.yml` بسازید و این را داخلش بگذارید:

<div dir="ltr">

```yaml
services:
  backend:
    env_file:
      - .env
    ports: !override
      - "127.0.0.1:8000:8000"
  db:
    ports: !override
      - "127.0.0.1:5432:5432"
  redis:
    ports: !override
      - "127.0.0.1:6379:6379"
```

</div>

این فایل دو کار می‌کند. همهٔ تنظیمات <code dir="ltr">.env</code> را به برنامه می‌رساند، و نمی‌گذارد پایگاه داده از اینترنت دیده شود. از این قدم نگذرید: پورت‌هایی که Docker باز می‌کند از فایروال `ufw` رد می‌شوند. نسخهٔ Docker Compose باید ۲٫۲۴ یا تازه‌تر باشد.

> **سرور خارج از ایران:** زیر `backend` یک خط <code dir="ltr">dns: !reset []</code> هم اضافه کنید. فایل اصلی برنامه را به دو DNS ایرانی وصل می‌کند.

**۴. روشنش کنید:**

<div dir="ltr">

```bash
docker compose up -d --build db redis backend
```

</div>

**۵. جلوی آن HTTPS بگذارید.** ساده‌ترین راه [Caddy](https://caddyserver.com) است که گواهی را خودش می‌گیرد و تازه نگه می‌دارد. کل فایل `Caddyfile` همین است:

<div dir="ltr">

```text
panel.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

</div>

**۶. وارد شوید.** آدرس پنل <code dir="ltr">https://panel.example.com/dashboard/</code> و نام کاربری `admin` است. رمز را این دستور نشان می‌دهد. بعد از ورود، آن را از «پروفایل من» عوض کنید.

<div dir="ltr">

```bash
grep SUPER_ADMIN_PASSWORD .env
```

</div>

## کارهای هرروزه

| کار | دستور |
|---|---|
| دیدن گزارش زنده | `docker compose logs -f backend` |
| وضعیت سرویس‌ها | `docker compose ps` |
| راه‌اندازی دوباره | `docker compose restart backend` |
| به‌روزرسانی | `git pull` و بعد `docker compose up -d --build db redis backend` |
| خاموش کردن | `docker compose down` |

> **مراقب باشید:** `docker compose down -v` پایگاه داده را برای همیشه پاک می‌کند.

راه‌اندازی دوباره، اسکرپ‌هایی را که در حال اجرا هستند نیمه‌کاره می‌گذارد. پنل آن‌ها را علامت می‌زند و دکمهٔ «ادامه» از همان‌جا دنبالشان می‌کند.

## اگر بالا نیامد

| چه می‌بینید | چه کار کنید |
|---|---|
| برنامه روشن نمی‌شود و در گزارش از `SECRET_KEY` یا `SUPER_ADMIN_PASSWORD` حرف می‌زند | قدم ۲ یا ۳ جا افتاده است. برنامه با رمز پیش‌فرض یا خالی روشن نمی‌شود. |
| `set POSTGRES_PASSWORD in .env` یا همین برای `REDIS_PASSWORD` | رمزها در <code dir="ltr">.env</code> خالی مانده‌اند. قدم ۲ را بزنید و دوباره روشن کنید. |
| رمز پایگاه داده را عوض کردید و دیگر وصل نمی‌شود | پایگاه داده فقط بار اول رمز را از <code dir="ltr">.env</code> می‌خواند. همان رمز قبلی را برگردانید. |
| `Permission denied` هنگام اجرای `docker` | با `sudo` بزنید، یا کاربر خودتان را به گروه `docker` اضافه کنید و یک بار خارج و وارد شوید. |
| عکس آگهی‌ها دیده نمی‌شوند | از سرویس `nginx` همین فایل استفاده کرده‌اید. تنظیماتش فقط بخشی از آدرس‌ها را رد می‌کند. قدم ۵ را انجام دهید. |

## قدم بعدی

- [راهنمای کاربری پنل](guide.fa.md) برای کسی که هر روز با آن کار می‌کند
- [وصل کردن گوشی دفتر](sms-forwarder.md) تا کدهای پیامکی خودشان برسند
- [بکاپ، بازگرداندن و نصب روی Kubernetes](operations.md)
- [همهٔ تنظیمات](configuration.md)

</div>
