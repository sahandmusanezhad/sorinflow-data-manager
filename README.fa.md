<div align="center" dir="rtl">

<a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.webp">
<img src="docs/readme/hero-light.webp" width="100%" alt="سورین‌فلو. خود پنل روی یک لپ‌تاپ و یک گوشی، روی میزی از سنگ مرمر، کنار قرارداد فروشِ امضاشده، خودکار و کلید خانه؛ پشت سرشان تهران و برج میلاد است و چراغی به شکل بی‌نهایت بالای لپ‌تاپ روشن است. زیر نام نوشته شده: از آگهی دیوار تا قرارداد.">
</picture>
</a>

# سورین‌فلو

**از آگهی دیوار تا قرارداد، در یک میز کار فارسی برای دفتر املاک**

<a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/"><img src="docs/readme/demo-fa.webp" width="366" alt="نسخهٔ نمایشی را باز کنید"></a>

<sub>خود پنل داخل مرورگر شما، با دادهٔ یک دفتر ساختگی؛ بدون رمز و بدون نصب.<br>مستقیم بروید به <a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/dashboard/">پنل کارمندها</a> یا <a href="https://sahandmusanezhad.github.io/sorinflow-data-manager/portal/">پورتال مشتری</a>.</sub>

[![CI](https://github.com/sahandmusanezhad/sorinflow-data-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/sahandmusanezhad/sorinflow-data-manager/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-6366f1?style=flat-square&logo=python&logoColor=white)](docs/development.md)
[![FastAPI](https://img.shields.io/badge/FastAPI-async-6366f1?style=flat-square&logo=fastapi&logoColor=white)](docs/architecture.md)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-33%20tables-6366f1?style=flat-square&logo=postgresql&logoColor=white)](docs/architecture.md#data-model)
[![Playwright](https://img.shields.io/badge/Playwright-collection-6366f1?style=flat-square&logo=playwright&logoColor=white)](docs/architecture.md#from-a-scrape-to-a-lead)
[![License: MIT](https://img.shields.io/badge/license-MIT-a78bfa?style=flat-square)](LICENSE)

**[گشتی در برنامه](#گشتی-در-برنامه)** · **[هوش مصنوعی](#شش-ایجنت-هوش-مصنوعی-با-سقف-هزینه)** · **[پشت صحنه](#پشت-صحنه)** · **[نصب و اجرا](#نصب-و-اجرا)** · **[مستندات](#مستندات)** · **[English](README.md)**

</div>

<div dir="rtl">

---

روز یک دفتر املاک با آگهی‌های دیگران شروع می‌شود. سورین‌فلو این آگهی‌ها را از [دیوار](https://divar.ir) جمع می‌کند، نوشتهٔ صاحب ملک را می‌خواند، قیمت را کنار قیمت همان محله می‌گذارد و مشتری‌ای را پیدا می‌کند که دنبال چنین خانه‌ای بود. مشاور پنل را باز می‌کند و فهرست تماس‌هایی را می‌بیند که ارزش گرفتن دارند. وقتی تماسی خوب پیش رفت، بازدید و معامله و کارهایش همان‌جا ثبت می‌شود.

اول در [نسخهٔ نمایشی](https://sahandmusanezhad.github.io/sorinflow-data-manager/) چرخی بزنید. روی رایانهٔ خودتان هم همه‌چیز با [یک دستور](#نصب-و-اجرا) بالا می‌آید و دادهٔ نمونه دارد.

## یک آگهی، از اول تا آخر

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/readme/journey-fa-dark.webp">
<img src="docs/readme/journey-fa-light.webp" width="100%" alt="شش کارت روی یک خط نور. چهارتای اول عکس‌های یک خانه‌اند، پنجمی گوشی‌ای با صف تماس و آخری قراردادی امضاشده. ۱، جمع شد: اسکرپ زمان‌بندی‌شده سر ساعتی که ذخیره کرده‌اید آگهی را پیدا می‌کند. ۲، خوانده شد: یک ایجنت از متن شلوغ آگهی چند واقعیت مرتب بیرون می‌کشد: طبقهٔ ۴ از ۵، تک‌برگ، آسانسور، پارکینگ، انباری، قابل معاوضه. ۳، سنجیده شد: قیمت متری ۲۳۲ میلیون کنار ۲۵ آگهی فروش همان محله، که میانه‌شان ۲۳۹ میلیون است. ۴، مشتری پیدا شد: با خواستهٔ تک‌تک مشتری‌ها سنجیده می‌شود و با یکی ۹۹ درصد می‌خواند. ۵، زنگ خورد: هر تماس یک ضربه است و بازدید خودش وارد تقویم می‌شود. ۶، قرارداد شد: معامله، وظیفه‌ها و یادآورهایش یک‌جا می‌مانند.">
</picture>

## گشتی در برنامه

</div>

<a href="docs/readme/dashboard-dark.webp">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/readme/dashboard-dark.webp">
<img src="docs/readme/dashboard-light.webp" width="100%" alt="داشبورد: سلام و احوال، چهار خط از کارهایی که امروز منتظرند، بعد آمار کلی، نمودار آگهی‌ها به تفکیک شهر و روند اسکرپ‌های اخیر">
</picture>
</a>

<p align="center" dir="rtl"><sub><b>داشبورد</b> با کارهای منتظر شروع می‌شود: تماس‌های امروز، تطبیق‌هایی که کسی ندیده، قیمت‌هایی که پایین آمده و آگهی‌های تازه.</sub></p>

<table>
<tr>
<td width="50%"><a href="docs/readme/property-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/property-dark.webp"><img src="docs/readme/property-light.webp" alt="پنجرهٔ یک آگهی: عکس بزرگ پذیرایی، برچسب‌هایی که ایجنت عکس زده، عنوان و مشخصات اصلی"></picture></a></td>
<td width="50%"><a href="docs/readme/calls-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/calls-dark.webp"><img src="docs/readme/calls-light.webp" alt="صف تماس: مشتری‌هایی که خواسته‌شان به آگهی تازه می‌خورد، هرکدام با شماره، دلیل تطبیق و امتیازی به درصد"></picture></a></td>
</tr>
<tr>
<td align="center" dir="rtl"><sub><b>یک آگهی.</b> عکس‌ها، چیزی که هوش مصنوعی در آن‌ها دیده، و همهٔ مشخصات در یک پنجره.</sub></td>
<td align="center" dir="rtl"><sub><b>تماس‌های امروز.</b> مشتری‌هایی که خواسته‌شان به آگهی تازه می‌خورد، تازه‌ترین‌ها اول، هرکدام با امتیاز و دلیلش.</sub></td>
</tr>
<tr>
<td><a href="docs/readme/calendar-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/calendar-dark.webp"><img src="docs/readme/calendar-light.webp" alt="یک ماه از تقویم شمسی با بازدیدها، تماس‌ها، جلسه‌های قرارداد و کارها به شکل برچسب رنگی"></picture></a></td>
<td><a href="docs/readme/scraper-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/scraper-dark.webp"><img src="docs/readme/scraper-light.webp" alt="اسکرپر: فرم یک اجرای تازه، دو برنامهٔ ذخیره‌شده و جدول اجراها با پیشرفت هرکدام"></picture></a></td>
</tr>
<tr>
<td align="center" dir="rtl"><sub><b>تقویم شمسی.</b> بازدید، جلسهٔ قرارداد، کار و یادآور کنار هم.</sub></td>
<td align="center" dir="rtl"><sub><b>اسکرپر.</b> برنامه‌های ذخیره‌شده سر ساعت خودشان اجرا می‌شوند و هر اجرا گزارش کارش را نگه می‌دارد.</sub></td>
</tr>
<tr>
<td><a href="docs/readme/filing-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/filing-dark.webp"><img src="docs/readme/filing-light.webp" alt="بایگانی: کمدها و زونکن‌ها و پوشه‌ها سمت راست، کارت آگهی‌ها سمت چپ"></picture></a></td>
<td><a href="docs/readme/insights-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/insights-dark.webp"><img src="docs/readme/insights-light.webp" alt="تحلیل قیمت: آگهی‌هایی که بیشترین فاصله را زیر قیمت محله دارند، با درصد و تعداد آگهی‌های پشت آن"></picture></a></td>
</tr>
<tr>
<td align="center" dir="rtl"><sub><b>بایگانی.</b> کمد، زونکن، پوشه؛ همان‌طور که دفتر روی کاغذ می‌چید، با کشیدن و رها کردن.</sub></td>
<td align="center" dir="rtl"><sub><b>زیر قیمت محله.</b> کنار هر درصد نوشته شده که از روی چند آگهی حساب شده است.</sub></td>
</tr>
<tr>
<td><a href="docs/readme/ai-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/ai-dark.webp"><img src="docs/readme/ai-light.webp" alt="صفحهٔ هوش مصنوعی: وضعیت اتصال، هزینهٔ امروز و این ماه، و یک کارت با کلید روشن و خاموش برای هر شش ایجنت"></picture></a></td>
<td><a href="docs/readme/forwarder-dark.webp"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/forwarder-dark.webp"><img src="docs/readme/forwarder-light.webp" alt="فرستندهٔ پیامک: یک گوشی ثبت‌شده با دو سیم‌کارت، و فهرست کدها با زمان رسیدن هرکدام"></picture></a></td>
</tr>
<tr>
<td align="center" dir="rtl"><sub><b>صفحهٔ هوش مصنوعی.</b> هر ایجنت امروز چقدر خرج کرده، با یک کلید برای هرکدام.</sub></td>
<td align="center" dir="rtl"><sub><b>فرستندهٔ پیامک.</b> کد ورود از گوشی دفتر در چند ثانیه به مرورگر منتظر می‌رسد.</sub></td>
</tr>
</table>

<img src="docs/readme/phones.webp" width="100%" alt="چهار گوشی کنار هم روبه‌روی شب تهران: داشبورد، صف تماس، یک آگهی و تقویم">

<p align="center" dir="rtl"><sub><b>همین پنل روی گوشی.</b> از داخل مرورگر نصب می‌شود و با تماس‌های امروز باز می‌شود.</sub></p>

<div dir="rtl">

> همهٔ صفحه‌ها خود برنامه‌اند، با دادهٔ ساختگی. هیچ آگهی، آدم یا شمارهٔ واقعی در آن‌ها نیست. خانه‌ها و شهر عکس‌های آزادند و [نام عکاس‌هایشان این‌جاست](docs/readme/README.md).

## شش ایجنت هوش مصنوعی با سقف هزینه

| ایجنت | کی کار می‌کند | به دفتر چه می‌دهد |
|---|---|---|
| **خوانندهٔ آگهی** | هر ۲ دقیقه | چیزهایی که صاحب ملک لابه‌لای متن گفته: نوع سند، طبقه، وضعیت، معاوضه و نشانه‌های مشکوک. کنار هرکدام میزان اطمینان آمده است. |
| **خوانندهٔ نیاز مشتری** | وقتی بخواهید | «یه واحد ۱۰۰ متری نوساز تا ۵ میلیارد، پارکینگ حتماً» را به معیارهای جستجو تبدیل می‌کند. فرم را پر می‌کند و ذخیره کردنش با آدم است. |
| **جستجوی معنایی و تکراری‌یاب** | هر ۳ دقیقه | جستجو با حرف خود مشتری، و نشان کردن خانه‌ای که دو بار آگهی شده است |
| **برچسب‌زن عکس** | هر ۵ دقیقه | بازسازی‌شده یا قدیمی، مبله یا خالی، عکس واقعی یا کارت تبلیغ مشاور املاک |
| **توضیح‌دهندهٔ پیشنهاد** | وقتی فهرست تطبیق‌ها باز می‌شود | یک خط فارسی که چرا این خانه به این مشتری می‌خورد. رتبه‌بندی را کد معمولی انجام می‌دهد و مدل لازم ندارد. |
| **دستیار دفتر «سورین»** | در تلگرام | با شش ابزارِ فقط‌خواندنی جواب می‌دهد. اگر جواب در هیچ‌کدام نباشد، همین را می‌گوید. |

همه از [یک ماژول](app/services/llm.py) رد می‌شوند. این ماژول قبل از فرستادن هر متنی شماره‌ها و ایمیل‌ها را می‌پوشاند، هزینهٔ هر درخواست را ثبت می‌کند و وقتی خرج روز به سقفی که گذاشته‌اید برسد، ایجنت‌ها را تا فردا نگه می‌دارد. هرکدام کلید خودش را دارد و دفتر بدون هیچ‌کدام هم کارش را می‌کند. [بیشتر دربارهٔ ایجنت‌ها](docs/ai-agents.md)

## پشت صحنه

</div>

```mermaid
flowchart RL
    divar["دیوار"]
    phone["گوشی دفتر<br/>کد پیامک را می‌فرستد"]
    llm["درگاه مدل‌های<br/>هوش مصنوعی"]
    subgraph app["سورین‌فلو، روی یک سرور"]
        scraper["جمع‌آوری<br/>مرورگر، خواندن، اعتبارسنجی"]
        agents["ایجنت‌ها<br/>خواندن، برچسب، توضیح"]
        state[("پایگاه داده<br/>و حافظهٔ موقت")]
        crm["مدیریت مشتری<br/>تطبیق، تماس، تقویم، معامله"]
        ops["نگه‌داری<br/>بکاپ، خلاصهٔ صبح، پایش"]
    end
    staff["پنل کارمندها"]
    portal["پورتال مشتری"]
    out["تلگرام، پیامک، ایمیل"]

    divar --> scraper
    phone --> scraper
    llm <--> agents
    scraper --> state
    agents <--> state
    state <--> crm
    state --> ops
    crm --> staff
    crm <--> portal
    ops --> out
```

<div dir="rtl">

یک برنامهٔ پایتون هم API و صفحه‌ها را می‌دهد، هم مرورگر را می‌گرداند و هم شانزده کار پس‌زمینه را پیش می‌برد. به همین خاطر یک دفتر کوچک با یک سرور معمولی راه می‌افتد. بهایش هم این است که اسکرپ‌های در حال اجرا در حافظه‌اند، پس فقط یک نسخه از برنامه اجرا می‌شود و راه‌اندازی دوباره آن‌ها را نیمه‌کاره می‌گذارد. [صفحهٔ معماری](docs/architecture.md) مسیر یک درخواست، یک اسکرپ و یک ثبت‌نام را در کد دنبال می‌کند.

## جزئیاتی که ارزش دیدن دارند

| تصمیم | کد | آزمون |
|---|---|---|
| **حرف زدن از قیمت مدرک می‌خواهد.** اگر در محله کمتر از هشت آگهی مشابه باشد، پنل می‌گوید نمی‌تواند قضاوت کند. | [`valuation.py`](app/services/valuation.py) | [`test_valuation.py`](tests/test_valuation.py) |
| **شمارهٔ تلفن بیرون نمی‌رود.** قبل از رسیدن متن به مدل و در گزارش‌ها پوشانده می‌شود، با رقم فارسی هم. | [`llm.py`](app/services/llm.py)<br>[`log_redaction.py`](app/log_redaction.py) | [`test_ai_core.py`](tests/test_ai_core.py)<br>[`test_log_redaction.py`](tests/test_log_redaction.py) |
| **کد به همان مرورگری می‌رسد که آن را خواسته.** دو حساب می‌توانند هم‌زمان منتظر باشند و هر گوشی فقط جواب حساب‌های صاحبش را می‌دهد. | [`otp_store.py`](app/scraper/otp_store.py)<br>[`forwarder.py`](app/services/forwarder.py) | [`test_otp_inbound.py`](tests/test_otp_inbound.py)<br>[`test_forwarder_devices.py`](tests/test_forwarder_devices.py) |
| **ورود زیر فشار هم محکم است.** حدس‌ها هم برای حساب و هم برای آدرس شمرده می‌شوند، کد یک‌بارمصرف فقط یک بار کار می‌کند، و نام ناشناس همان‌قدر طول می‌کشد که نام آشنا. | [`verification.py`](app/services/verification.py) | [`test_login_hardening.py`](tests/test_login_hardening.py) |
| **بکاپ با بازگرداندن ثابت می‌شود.** یک آزمون بستهٔ کامل را رمز می‌کند، برای تلگرام تکه‌تکه می‌کند، دوباره می‌چسباند و در پایگاه دادهٔ خالی باز می‌کند. | [`dr_backup.sh`](scripts/dr_backup.sh) | [`test_dr_roundtrip.py`](tests/test_dr_roundtrip.py) |
| **به‌روزرسانی جدول‌ها هیچ‌وقت نسخهٔ تازه را معطل نمی‌کند.** هر قدم بعد از پنج ثانیه انتظار برای قفل کنار می‌کشد، و CI مدل‌ها را با یک PostgreSQL واقعی مقایسه می‌کند. | [`database.py`](app/database.py) | [`test_pg_migration.py`](tests/test_pg_migration.py) |
| **پنل به هیچ CDN وابسته نیست.** قلم‌ها، آیکون‌ها و کتابخانه‌ها از سرور خودش می‌آیند و هیچ جواب API در مرورگر ذخیره نمی‌شود. | [`sw.js`](frontend/sw.js) | [`test_phones_and_cdn.py`](tests/test_phones_and_cdn.py)<br>[`test_pwa.py`](tests/test_pwa.py) |

## به عدد

</div>

<table align="center" dir="rtl">
<tr>
<td align="center" width="25%"><h3>۲۹۹</h3><sub>عملیات API</sub></td>
<td align="center" width="25%"><h3>۳٬۶۰۰+</h3><sub>آزمون خودکار</sub></td>
<td align="center" width="25%"><h3>۳۳</h3><sub>جدول پایگاه داده</sub></td>
<td align="center" width="25%"><h3>۱۶</h3><sub>کار پس‌زمینه</sub></td>
</tr>
<tr>
<td align="center"><h3>۱۷۴</h3><sub>شهر</sub></td>
<td align="center"><h3>۱۷</h3><sub>دستهٔ آگهی</sub></td>
<td align="center"><h3>۱۲</h3><sub>دسترسی جداگانه</sub></td>
<td align="center"><h3>۰</h3><sub>مرحلهٔ ساخت برای فرانت</sub></td>
</tr>
</table>

<p align="center" dir="rtl"><sub>این عددها از روی کد شمرده شده‌اند و <a href="tests/test_docs.py">یک آزمون</a> درستی‌شان را نگه می‌دارد. <a href="docs/development.md#counting-it-yourself">خودتان هم بشمارید</a></sub></p>

<div dir="rtl">

## نصب و اجرا

فقط Git و [Docker](https://docs.docker.com/get-docker/) لازم است:

<div dir="ltr">

```bash
git clone https://github.com/sahandmusanezhad/sorinflow-data-manager.git
cd sorinflow-data-manager
scripts/local_up.sh
```

</div>

این اسکریپت برنامه را می‌سازد، روشن می‌کند و با آگهی و مشتری و اجرای ساختگی پر می‌کند. بار اول حدود ۲٫۷ گیگابایت دانلود دارد، پس کمی صبر کنید. دفعه‌های بعد حدود یک دقیقه طول می‌کشد.

بعد [localhost:8000/dashboard](http://localhost:8000/dashboard/) را باز کنید. رمز همهٔ حساب‌های نمونه `local-pass-1234` است.

| نام کاربری | این حساب کیست |
|---|---|
| `owner` | مدیر دفتر. همه‌چیز را می‌بیند و کارمندها را اضافه و کم می‌کند. |
| `manager1` | کارمندی که همهٔ بخش‌ها برایش باز است |
| `agent1` و `agent2` | مشاورهایی که فقط املاک، CRM و آمار را دارند |
| `root` | برنامه‌نویس |

مستندات زندهٔ API در [localhost:8000/api/docs](http://localhost:8000/api/docs) است. برای خاموش کردن:

<div dir="ltr">

```bash
docker compose -f docker-compose.local.yml down
```

</div>

نسخهٔ نمونه فقط روی همین رایانه باز می‌شود و خودش سراغ دیوار نمی‌رود. برای نصب واقعی در یک دفتر، [صفحهٔ نصب](docs/install.fa.md) قدم‌به‌قدم پیش می‌رود.

## چه چیزی کجاست

| پوشه | داخلش |
|---|---|
| `app/api/routes` | یک فایل برای هر بخش پنل |
| `app/scraper` | جمع‌آوری، خواندن و اعتبارسنجی آگهی |
| `app/crm` | صف تماس، تطبیق، پایش قیمت، خلاصهٔ صبح |
| `app/ai` | ایجنت‌های هوش مصنوعی |
| `app/services` | درگاه مدل‌ها، قیمت‌سنجی، بکاپ، پیامک، ایمیل، پایش |
| `app/auth` | توکن، نقش و دسترسی |
| `app/models` | جدول‌های پایگاه داده |
| `frontend` | پنل، پورتال مشتری و صفحهٔ معرفی، با HTML و CSS و JS ساده |
| `migrations` | تغییرهای پایگاه داده با Alembic |
| `demo` | نسخهٔ نمایشی: همین پنل، بدون سرور پشتش |
| `tests` | آزمون‌ها، روی PostgreSQL واقعی |
| `k8s`، `deploy` و `scripts` | اجرا روی سرور |

## مستندات

به فارسی:

| صفحه | به چه دردی می‌خورد |
|---|---|
| [راهنمای پنل](docs/guide.fa.md) | کار هرروزه با همهٔ بخش‌ها، برای مشاور و مدیر |
| [نصب و راه‌اندازی](docs/install.fa.md) | از رایانهٔ خودتان تا سرور دفتر |
| [بازیابی فاجعه](docs/DR.fa.md) | وقتی سرور از دست رفته است |
| [رلهٔ تلگرام](deploy/telegram-relay/README.fa.md) | وقتی سرور به تلگرام وصل نمی‌شود |

به انگلیسی، برای برنامه‌نویس‌ها: [معماری](docs/architecture.md) · [ایجنت‌های هوش مصنوعی](docs/ai-agents.md) · [API](docs/api.md) · [تنظیمات](docs/configuration.md) · [توسعه](docs/development.md) · [نگه‌داری از سرور](docs/operations.md) · [فرستندهٔ پیامک](docs/sms-forwarder.md) · [رمزها](docs/SECRETS.md)

## استفادهٔ مسئولانه

سورین‌فلو با حساب‌هایی وارد دیوار می‌شود که مال خودتان است و خودتان تأییدشان کرده‌اید. آگهی‌ها نام و شمارهٔ آدم‌های واقعی را دارند. قبل از وصل کردن برنامه به سایت واقعی، شرایط استفادهٔ دیوار و قانون‌های حریم خصوصی را بخوانید، فقط چیزی را جمع کنید که دفترتان لازم دارد، و پایگاه داده، بکاپ‌ها و پوشهٔ `data` را خصوصی نگه دارید.

## مشارکت و امنیت

روش کار در [CONTRIBUTING.md](CONTRIBUTING.md) آمده است. مشکل امنیتی را [خصوصی](SECURITY.md) گزارش کنید، نه در Issue عمومی.

## سازندگان و مجوز

سورین‌فلو را یک تیم کوچک در تکسو ساخت و همان سیستمی است که پشت sorinflow.com کار می‌کند. این ریپو را [Sahand Musanezhad](https://github.com/sahandmusanezhad)، یکی از برنامه‌نویس‌های همان تیم، نگه می‌دارد. اینجا نسخهٔ تمیزشدهٔ کد است، بدون تاریخچهٔ قدیمی.

با [مجوز MIT](LICENSE) منتشر شده و حق نشرش با Tecso-Dev است. قلم پنل «استعداد» است و کتابخانه‌های Bootstrap، Bootstrap Icons، Chart.js، jQuery، Lottie، persian-date، persian-datepicker و QRCode.js از سرور خودش بارگذاری می‌شوند.

</div>
