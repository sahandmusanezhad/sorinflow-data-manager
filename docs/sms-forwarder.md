# SMS forwarder

Divar sends a code by SMS when an account signs in, and sometimes when a run opens an
ad's contact details. The forwarder is an app on the phone that holds the SIM. It
passes the code to SorinFlow, and the waiting browser types it by itself, usually
within seconds. Without a phone, the run waits and the panel asks a person.

- [How a code travels](#how-a-code-travels)
- [Connect a phone](#connect-a-phone)
- [What the phone sends](#what-the-phone-sends)
- [What the server decides](#what-the-server-decides)
- [Offer an app of your own](#offer-an-app-of-your-own)
- [When codes do not arrive](#when-codes-do-not-arrive)

## How a code travels

```mermaid
sequenceDiagram
    participant S as Run in the browser
    participant D as Divar
    participant P as Office phone
    participant A as SorinFlow

    S->>D: Open the contact details
    D->>P: SMS with a code
    S->>A: Waiting for a code, for this account
    P->>A: POST /api/scraper/otp-inbound, signed
    A->>A: Is this phone allowed to answer for that account?
    A->>S: The code
    S->>D: Types it and goes on
```

A phone answers only for the numbers of its owner. Two accounts can wait for a code at
the same time, and each code goes to the request of its own account, never to the most
recent one.

## Connect a phone

1. In the panel, open **فرستندهٔ پیامک** and press **افزودن گوشی**. Give the phone a name
   and the number of its SIM. A phone with two SIMs takes both numbers.
2. The guide that opens links to the app,
   [SMS to URL Forwarder](https://f-droid.org/packages/tech.bogomolov.incomingsmsgateway/).
   It is free, [open source](https://github.com/bogkonstantin/android_income_sms_gateway_webhook)
   and for Android only. It is not on Google Play, which does not accept apps that read
   SMS for this purpose.
3. In the app, make two rules and copy their values out of the guide. They hold the
   server's address, the number of the SIM and this phone's own secret. With two SIMs,
   make both rules once for each.

   | Rule | Text filter | `kind` in its body |
   |---|---|---|
   | Contact codes | `اطلاعات تماس` | `contact` |
   | Login codes | `کد تایید` | `login` |

4. Press **Test** in the app, and right after it **بررسی اتصال** in the panel.
5. Stop the phone from closing the app. This step decides whether it still works
   tomorrow:

   | Setting | Value |
   |---|---|
   | Battery, for this app | No restrictions |
   | Autostart, on Xiaomi | On |
   | Pause app activity if unused | Off |
   | Allow restricted settings, on Android 13 and newer | Allowed, before the SMS permission |
   | The list of recent apps | Lock the app there |
   | RCS in Google Messages | Off, because an RCS message is not an SMS |

The [user guide](guide.fa.md#۷-فرستندهٔ-پیامک) has the same steps in Persian, for the
person who holds the phone.

Every phone has its own secret. **کلید تازه** makes a new one and shuts the old phone out
at once, which is what to press when a phone is lost. Removing one phone does not touch
the others.

## What the phone sends

Two endpoints take the phone's traffic. They stand outside the login and check every
request themselves.

| Endpoint | When | Body |
|---|---|---|
| `POST /api/scraper/otp-inbound` | an SMS from Divar arrived | `{"kind", "account", "code", "text", "sim", "sentStamp", "receivedStamp"}` |
| `POST /api/scraper/forwarder-heartbeat` | every 5 minutes, from an app that can | `{"account", "battery", "network", "version"}` |

- `kind` is `contact`, `login` or `test`. Without it, the server decides from the text.
- `account` is the Divar number, which is the number of the SIM.
- `code` may be empty. The server then looks for `Code:` and six digits in `text`,
  Persian digits included.
- `sentStamp` and `receivedStamp` are the phone's times in milliseconds.

The guide gives the app this body, and the app fills in what stands between the percent
signs. The server reads the code from `text`:

```text
{"kind":"contact","account":"<the SIM's number>","text":"%text%","sim":"%sim%",
 "sentStamp":%sentStamp%,"receivedStamp":%receivedStamp%}
```

The request says who it is in its headers:

| Header | Value |
|---|---|
| `X-Forwarder-Id` | the phone's id from the panel |
| `X-Signature` | HMAC-SHA256 of the raw body with the phone's secret, in hex |
| `X-OTP-Secret` | the secret itself, for an app that cannot sign. Use it over HTTPS only. |

Try it from a terminal. Register a phone with the SIM number `09120000099`, and copy its
id and secret from the headers in the guide:

```bash
DEVICE=the-phone-id
SECRET=the-phone-secret
BODY='{"kind":"test","account":"09120000099","text":"Code: 123456"}'
SIGNATURE=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $NF}')

curl -s http://localhost:8000/api/scraper/otp-inbound \
  -H "X-Forwarder-Id: $DEVICE" -H "X-Signature: $SIGNATURE" -d "$BODY"
```

```json
{"matched": false, "kind": "test", "reason": "test", "latency_ms": null}
```

An older setup without a phone id still works with one shared secret, the setting
`OTP_INBOUND_SECRET`.

| Answer | Meaning |
|---|---|
| `401` | unknown or disabled phone, or a wrong signature. The three look the same from outside. |
| `403` | the phone is real, but that Divar number is not its owner's |
| `422` | the body is not valid JSON of this shape |
| `429` | more than 20 requests a minute from one address |
| `503` | no phone id was sent and no shared secret is set |

## What the server decides

Every message leaves a line in the SMS log, with its reason:

| `reason` | What happened |
|---|---|
| `matched` | a run was waiting for this account, and it got the code |
| `parked_early` | the code came before the request. It waits 2 minutes, and the run takes it the moment it asks. |
| `parked_for_login` | a login code. It waits 3 minutes for the login form at `GET /api/scraper/login-code/{account}`, which hands it out once. |
| `stale_code` | the code was sent before the current request, so it belongs to an earlier SMS |
| `already_answered` | somebody typed a code first |
| `no_code_in_text` | the message had no code in it |

The clock of a phone can be wrong. The server compares the phone's own two times with its
own clock and corrects for the difference before it calls a code stale.

When no code comes, the browser presses Divar's «ارسال مجدد» after
`OTP_RESEND_AFTER_SECONDS` (90 seconds), at most twice per challenge. The total wait does
not grow. After `OTP_NOTIFY_AFTER_SECONDS` the owner of the run gets a message.

The full code never reaches the database. The log keeps its last two digits.

## Offer an app of your own

An office can build a forwarder app of its own and set its phones up by a scan. The guide
then shows a button that downloads this app, and a QR code. There are two ways to hand it
over:

- Name the GitHub repository of its releases in `FORWARDER_APP_REPO`. The server keeps a
  copy of the latest APK, because GitHub's downloads are slow or blocked for some Iranian
  carriers, and looks for a newer one every `APK_MIRROR_HOURS`.
- Or put the APK into `DOWNLOADS_PATH` yourself, as `sorinflow-forwarder.apk`. Docker
  Compose keeps that folder at `data/downloads`.

The app has to understand the link in the QR code:

```text
sorinflow://setup?server=https%3A%2F%2Fyour-domain&account=09120000001&account2=09120000011&device=the-phone-id&secret=the-phone-secret
```

`account2` is there only for a phone with two SIMs. The link holds the phone's secret, so
the panel keeps the code covered until somebody taps it. An app that also sends heartbeats
lets the panel notice when its phone goes quiet.

## When codes do not arrive

The panel shows two separate facts about each phone. **Online** means a heartbeat came in
the last 10 minutes. **Delivering** means codes have come through. A phone can be online
and deliver nothing, for example with a wrong text filter.

An app without a heartbeat says nothing between two messages. The panel then shows when the
last message came, and does not call the phone offline.

| What you see | Look at |
|---|---|
| Never seen | the server's address and the secret in the app, then press the app's test button |
| Offline | the phone's internet and the battery settings above |
| Online, but no codes | the text filters, the SMS permission, and RCS |
| Codes arrive late | the two times in the log. Sent to received is the mobile carrier, received to server is the phone. |
| «ساعت گوشی» in the log | set the phone's date and time to automatic |

When a phone with a heartbeat worked and then goes quiet, its owner gets one e-mail with
the steps to check, and another one only after 12 hours.

For a graph, `/metrics` has the histogram `sorinflow_otp_delivery_seconds`: the seconds
from Divar sending the SMS to the code being typed.

The code is in [`app/services/forwarder.py`](../app/services/forwarder.py) (who may answer
for whom), [`app/scraper/otp_store.py`](../app/scraper/otp_store.py) (the codes that wait)
and [`app/services/forwarder_watch.py`](../app/services/forwarder_watch.py) (the warning).
