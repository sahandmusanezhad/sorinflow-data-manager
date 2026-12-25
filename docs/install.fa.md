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

**۱. کد را بگیرید و روشنش کنید:**

<div dir="ltr">

```bash
git clone https://github.com/sahandmusanezhad/sorinflow-data-manager.git
cd sorinflow-data-manager
./start.sh db redis backend
```

</div>

اسکریپت `start.sh` بار اول فایل <code dir="ltr">.env</code> را با رمزهای تصادفی تازه می‌سازد، برنامه را آماده می‌کند و صبر می‌کند تا بالا بیاید. دفعه‌های بعد به رمزها دست نمی‌زند. پایگاه داده، Redis و خود برنامه فقط از روی همین سرور باز می‌شوند، نه از اینترنت.

> **سرور خارج از ایران:** فایل `docker-compose.yml` برنامه را به دو DNS ایرانی وصل می‌کند. قبل از روشن کردن، کنارش فایل `docker-compose.override.yml` را با این چند خط بسازید. نسخهٔ Docker Compose باید ۲٫۲۴ یا تازه‌تر باشد.

<div dir="ltr">

```yaml
services:
  backend:
    dns: !reset []
```

</div>

**۲. دامنهٔ خودتان را بنویسید** و دوباره روشنش کنید. جای `panel.example.com` دامنهٔ خودتان را بگذارید:

<div dir="ltr">

```bash
sed -i "s|^DOMAIN=.*|DOMAIN=panel.example.com|" .env
./start.sh db redis backend
```

</div>

**۳. جلوی آن HTTPS بگذارید.** ساده‌ترین راه [Caddy](https://caddyserver.com) است که گواهی را خودش می‌گیرد و تازه نگه می‌دارد. کل فایل `Caddyfile` همین است:

<div dir="ltr">

```text
panel.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

</div>

> **گواهی آماده دارید؟** پس Caddy لازم نیست و `nginx` خودِ برنامه کافی است. فایل‌های `fullchain.pem` و `privkey.pem` را در پوشهٔ `nginx/ssl` بگذارید و <code dir="ltr">./start.sh</code> را بدون آن سه نام بزنید.

**۴. وارد شوید.** آدرس پنل <code dir="ltr">https://panel.example.com/dashboard/</code> و نام کاربری `admin` است. رمز را این دستور نشان می‌دهد. بعد از ورود، آن را از «پروفایل من» عوض کنید.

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
| به‌روزرسانی | `git pull` و بعد <code dir="ltr">./start.sh db redis backend</code> |
| خاموش کردن | `docker compose down` |

> **مراقب باشید:** `docker compose down -v` پایگاه داده را برای همیشه پاک می‌کند.

راه‌اندازی دوباره، اسکرپ‌هایی را که در حال اجرا هستند نیمه‌کاره می‌گذارد. پنل آن‌ها را علامت می‌زند و دکمهٔ «ادامه» از همان‌جا دنبالشان می‌کند.

## اگر بالا نیامد

| چه می‌بینید | چه کار کنید |
|---|---|
| پیام `set POSTGRES_PASSWORD in .env`، یا در گزارش برنامه حرف `SECRET_KEY` یا `SUPER_ADMIN_PASSWORD` است | رمزهای فایل <code dir="ltr">.env</code> خالی یا همان نمونه‌اند. اگر هنوز داده‌ای ندارید، این فایل را پاک کنید و <code dir="ltr">start.sh</code> را دوباره بزنید تا رمز بسازد. |
| `port is already allocated` برای پورت ۸۰ یا ۴۴۳ | برنامهٔ دیگری مثل Caddy این پورت را گرفته است. <code dir="ltr">start.sh</code> را با همان سه نام بزنید تا `nginx` روشن نشود. |
| رمز پایگاه داده را عوض کردید و دیگر وصل نمی‌شود | پایگاه داده فقط بار اول رمز را از <code dir="ltr">.env</code> می‌خواند. همان رمز قبلی را برگردانید. |
| `Permission denied` هنگام اجرای `docker` | با `sudo` بزنید، یا کاربر خودتان را به گروه `docker` اضافه کنید و یک بار خارج و وارد شوید. |

## قدم بعدی

- [راهنمای کاربری پنل](guide.fa.md) برای کسی که هر روز با آن کار می‌کند
- [وصل کردن گوشی دفتر](sms-forwarder.md) تا کدهای پیامکی خودشان برسند
- [بکاپ، بازگرداندن و نصب روی Kubernetes](operations.md)
- [همهٔ تنظیمات](configuration.md)

</div>
