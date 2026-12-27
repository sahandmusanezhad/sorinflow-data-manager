# Configuration

Every setting is an environment variable, read once at start-up by
[`app/config.py`](../app/config.py). The sample stack needs none of this:
[`scripts/local_up.sh`](../scripts/local_up.sh) copies working values from
`.env.local.example`. This page is for a real installation.

- [Where a value comes from](#where-a-value-comes-from)
- [What you have to set](#what-you-have-to-set)
- [All settings](#all-settings)

## Where a value comes from

1. **The environment** of the process.
2. **A `.env` file** in the working directory. The environment wins over it.
3. **The panel**, for the settings an owner changes without a deploy: SMS, e-mail,
   Telegram and the AI models. Keys saved there are encrypted with a key derived
   from `SECRET_KEY` and never sent back to the browser.

For SMS, e-mail and Telegram the environment wins over the panel. For the AI models
the panel wins, so the owner can try another model at once.

> [!IMPORTANT]
> With Docker Compose every line of `.env` reaches the application. In Kubernetes a
> setting reaches it only when [`k8s/04-backend.yaml`](../k8s/04-backend.yaml) lists it.

## What you have to set

| Setting | Why |
|---|---|
| `POSTGRES_PASSWORD`, `REDIS_PASSWORD` | Compose stops without them |
| `DATABASE_URL`, `REDIS_URL` | built from the two above by Compose, written by hand elsewhere |
| `SECRET_KEY` | signs every login. In production the application refuses to start with a published value or fewer than 32 characters |
| `SUPER_ADMIN_PASSWORD` | the first account. In production an empty database without it stops the start |

`openssl rand -hex 32` makes a good value for each. Where to keep them is in
[Secrets](SECRETS.md).

## All settings

### Application

| Setting | Default | What it does |
|---|---|---|
| `ENVIRONMENT` | `production` | Turns the safety checks at start-up on. With any other value a sign-up code is included in the API's answer, so use another value only on your own machine |
| `SECRET_KEY` | none that works | Signs logins and encrypts the keys saved in the panel. Changing it signs everybody out and makes those keys unreadable |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | How long a login lasts |
| `API_KEY` | empty | An extra gate for calls without a login. Empty switches it off |
| `CORS_ORIGINS` | empty | Other sites that may call the API from a browser, separated by commas. The panel, the portal and the landing page need none |
| `DOMAIN` | `sorinflow.com` | Your address, without `https://`. Links in e-mails, in Telegram messages and in the setup of the forwarder phones lead there |
| `SERVER_IP` | empty | Shown on the monitoring screen |
| `DEBUG` | `false` | Reloads the code when the file is started directly with Python |
| `APP_NAME` | `SorinFlow Divar Scraper` | The name `/api/info` answers with |
| `APP_VERSION` | `1.0.0` | The version `/health` and `/api/info` answer with |

### Database and Redis

| Setting | Default | What it does |
|---|---|---|
| `DATABASE_URL` | none that works | `postgresql+asyncpg://user:password@host:5432/name` |
| `REDIS_URL` | none that works | `redis://:password@host:6379/0` |

### First accounts

Read only while the account does not exist yet. Changing a value later changes
nothing.

| Setting | Default | What it does |
|---|---|---|
| `SUPER_ADMIN_USERNAME` | `admin` | The agency's owner |
| `SUPER_ADMIN_PASSWORD` | none that works | The owner's first password |
| `ROOT_USERNAME` | `root` | The developer's account |
| `ROOT_PASSWORD` | empty | Empty means no such account is created |
| `ROOT_EMAIL` | empty | Its e-mail address |

### Collection

The defaults are slow on purpose. They keep the load on Divar low, and slower is the
safe direction.

| Setting | Default | What it does |
|---|---|---|
| `SCRAPER_HEADLESS` | `true` | Runs the browser without a window |
| `SCRAPER_DELAY_MIN` | `2.0` | The shortest pause between two pages, in seconds |
| `SCRAPER_DELAY_MAX` | `5.0` | The longest one |
| `SCRAPER_REVEAL_MIN_GAP_SECONDS` | `12.0` | The least time between two requests for a phone number |
| `SCRAPER_REVEAL_DWELL_MIN` | `4.0` | The shortest time on an ad before its number is asked for |
| `SCRAPER_REVEAL_DWELL_MAX` | `22.0` | The longest one. It grows with the length of the ad |
| `SCRAPER_REVEAL_BREAK_EVERY` | `12` | A longer break after about this many numbers. `0` switches it off |
| `SCRAPER_REVEAL_BREAK_SECONDS` | `90.0` | How long that break is, roughly |
| `SCRAPER_CHALLENGE_COOLDOWN_SECONDS` | `45.0` | The pause after Divar asks for a code |
| `COOKIE_ROTATE_EVERY` | `100` | Listings per account before the run moves to the owner's next one. `0` never does |
| `SCRAPER_REST_AFTER_REVEALS` | `50` | An account that was asked for a code after this many numbers rests |
| `SCRAPER_REST_HOURS` | `24.0` | For how long |
| `SCRAPER_CHALLENGE_GOAL_REVEALS` | `100` | The target a finished run compares itself with |
| `DIVAR_SESSION_CHECK_MINUTES` | `10` | How often the saved sessions are checked. `0` switches it off |
| `DIVAR_LOGIN_URL` | `https://divar.ir/my-divar/my-posts` | The page where the browser signs in to Divar |
| `DIVAR_PHONE_NUMBER` | empty | A fallback account for a run that belongs to nobody. Leave it empty in an office with several people |

The nine that set the pace, from `SCRAPER_REVEAL_MIN_GAP_SECONDS` to
`SCRAPER_CHALLENGE_GOAL_REVEALS`, also answer to the name of their field in
[`config.py`](../app/config.py), such as `REST_HOURS`. That was their only name for a while.

### Codes from Divar

| Setting | Default | What it does |
|---|---|---|
| `OTP_WAIT_FOR_HUMAN` | `true` | Keeps a run waiting until somebody enters the code. `false` lets it finish without phone numbers |
| `OTP_WAIT_TIMEOUT` | `300` | How long it waits when the setting above is off, in seconds |
| `OTP_WAIT_MAX_SECONDS` | `21600` | The longest wait when it is on |
| `OTP_NOTIFY_AFTER_SECONDS` | `120` | Then the person who can answer gets an e-mail |
| `OTP_RESEND_AFTER_SECONDS` | `90` | Then the browser asks Divar to send the code again, twice at most |
| `OTP_INBOUND_SECRET` | empty | One shared secret for older forwarder phones. Phones registered in the panel have their own |
| `FORWARDER_WATCH_MINUTES` | `5.0` | How often the office phones are checked. `0` switches it off |
| `FORWARDER_APP_REPO` | empty | The GitHub repository of [a forwarder app of your own](sms-forwarder.md#offer-an-app-of-your-own), `owner/name`. The panel then offers its latest release instead of the free app |
| `APK_MIRROR_HOURS` | `6.0` | How often that release is fetched. `0` switches it off |

### Pictures

| Setting | Default | What it does |
|---|---|---|
| `MAX_IMAGES_PER_PROPERTY` | `20` | Photos kept for one listing |
| `MAX_IMAGE_BYTES` | `8388608` | The largest file, 8 MB |
| `MAX_IMAGE_PIXELS` | `40000000` | The largest picture once it is opened. Counts for uploads as well |

### Background jobs

| Setting | Default | What it does |
|---|---|---|
| `SCRAPE_SCHEDULER` | `true` | Starts saved runs at their hour |
| `MATCH_ENGINE` | `true` | Compares new listings with customers. `false` also stops the price watch, the morning digest and the background agents |
| `DIGEST_HOUR` | `8` | When the morning digest goes out, in Tehran time. `-1` switches it off |

### AI agents

[AI agents](ai-agents.md) explains these. Empty means the agents stay quiet.

| Setting | Default | What it does |
|---|---|---|
| `LLM_API_KEY` | empty | The gateway's key |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Any gateway that speaks the OpenAI API |
| `LLM_MODEL` | `gpt-4o-mini` | Writes Persian for people |
| `LLM_MODEL_READ` | `openai/gpt-4.1-mini` | Reads listings and wishes |
| `LLM_MODEL_VISION` | `openai/gpt-4.1-mini` | Looks at photos |
| `LLM_MODEL_EMBED` | `openai/text-embedding-3-small` | Turns text into vectors |
| `LLM_PRICE_PER_MILLION` | `1.0` | Dollars for a million tokens, for a gateway that does not say what a call cost. The daily limit counts with it. `0` means free |
| `LIARA_API_TOKEN` | empty | Shows the credit of an account at Liara, one of the gateways |

### SMS

| Setting | Default | What it does |
|---|---|---|
| `KAVENEGAR_API_KEY` | empty | The main provider. Also in the panel |
| `KAVENEGAR_SENDER` | empty | The sending line. Also in the panel |
| `KAVENEGAR_OTP_TEMPLATE` | empty | The approved template for codes. Without it a code goes as a plain SMS |
| `KAVENEGAR_PUSH_APP_ID` | empty | Browser notifications for visitors of the landing page and the portal, through your app at Kavenegar. Empty leaves its script out |
| `MELIPAYAMAK_API_KEY` | empty | The second provider |
| `MELIPAYAMAK_FROM` | empty | Its sending line |

### E-mail

| Setting | Default | What it does |
|---|---|---|
| `SMTP_HOST` | empty | The mail server. Also in the panel |
| `SMTP_PORT` | `587` | Its port |
| `SMTP_USER` | empty | The account |
| `SMTP_PASSWORD` | empty | For Gmail an app password, not the account's own |
| `NOTIFICATION_EMAIL` | empty | Gets a message for every new listing |

### Telegram

The backups, the morning digest and the assistant share these. The token and the chat
can also be entered on the panel's backup screen.

| Setting | Default | What it does |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | empty | The bot, from `@BotFather` |
| `TELEGRAM_CHAT_ID` | empty | The chats it writes to. With both in the environment it also announces new listings |
| `TELEGRAM_DIRECT_FIRST` | `1` | Tries Telegram directly before the ways around. `0` for a server that never reaches it |
| `TELEGRAM_PROXY` | empty | An HTTP or SOCKS5 proxy |
| `TELEGRAM_API_BASE` | empty | A relay in front of Telegram, see [the relay's page](../deploy/telegram-relay/README.fa.md) |
| `TELEGRAM_RELAY_KEY` | empty | The relay's key |

### Customer portal and sign-in

| Setting | Default | What it does |
|---|---|---|
| `PUBLIC_AUTH_ENABLED` | `false` | Opens the portal, and shows the ways to it on the landing page. Set up SMS or e-mail first, because a visitor needs a code |
| `AUTH_SMS_PROVIDER` | `kavenegar` | `kavenegar`, `melipayamak` or `console`. The last one writes the code to the log and refuses to work in production |
| `AUTH_CODE_LENGTH` | `5` | Digits in a code |
| `AUTH_CODE_TTL_SECONDS` | `180` | How long it is valid |
| `AUTH_CODE_RESEND_COOLDOWN` | `90` | The wait before another one |
| `AUTH_CODE_MAX_ATTEMPTS` | `5` | Wrong guesses before a code is burned |
| `AUTH_CODE_MAX_SENDS_PER_HOUR` | `5` | Codes for one person in an hour |
| `AUTH_SMS_DAILY_CAP` | `200` | Codes by SMS in a day for everybody together. `0` removes the limit |
| `AUTH_LOGIN_MAX_ATTEMPTS` | `10` | Login attempts for one account in 15 minutes |

### Proxies

| Setting | Default | What it does |
|---|---|---|
| `PROXY_ENABLED` | `false` | Uses the proxies saved in the panel |
| `PROXY_LIST` | empty | Proxies from the environment, separated by commas |
| `PROXY_REFRESH_HOURS` | `24.0` | How often they are tested. `0` switches it off |

### Monitoring

| Setting | Default | What it does |
|---|---|---|
| `METRICS_TOKEN` | empty | Opens `/metrics` for whoever sends it. Empty answers 404 |
| `GCP_ENABLED` | `false` | Sends logs and figures to Google Cloud |
| `GCP_PROJECT_ID` | empty | The project |
| `GCP_SERVICE_ACCOUNT_JSON` | empty | The service account, as JSON or as a path to the file |
| `GCP_LOG_NAME` | `sorinflow` | The name of the log |
| `GCP_PUBSUB_TOPIC` | empty | Also publishes the log to this topic |
| `GCP_LOCATION` | `ir-tehran` | A label on every entry |
| `GCP_NAMESPACE` | `sorinflow` | A label on every entry |
| `GCP_NODE_ID` | `backend` | A label on every entry |
| `GCP_EXPORT_INTERVAL` | `60` | Seconds between two exports |
| `GCP_BATCH_SIZE` | `200` | Log entries in one request |
| `GCP_TIMEOUT_SECONDS` | `10.0` | How long a request may take |

### Paths

The defaults fit the container. Change them only when you run the application without
Docker.

| Setting | Default | What is there |
|---|---|---|
| `IMAGES_PATH` | `/app/data/images` | Photos |
| `COOKIES_PATH` | `/app/data/cookies` | Divar sessions |
| `DOWNLOADS_PATH` | `/app/data/downloads` | The office's own forwarder app |
| `LOGS_PATH` | `/app/logs` | Logs |
