# AI agents

Six agents work beside the office. None of them is needed for the panel to run, and
each one has its own switch. This page says what each agent reads, what it writes,
what leaves your server and what it costs.

- [Turning them on](#turning-them-on)
- [The six agents](#the-six-agents)
- [One door to the model](#one-door-to-the-model)
- [What leaves your server](#what-leaves-your-server)
- [Money](#money)
- [Choosing a model](#choosing-a-model)
- [Adding an agent](#adding-an-agent)

## Turning them on

Any gateway that speaks the OpenAI API will do. Two settings connect it, and without
them every agent stays quiet:

```dotenv
LLM_API_KEY=your-key
LLM_BASE_URL=https://api.openai.com/v1
```

Four more choose a model for each kind of work:

| Setting | Work | Default |
|---|---|---|
| `LLM_MODEL` | `write`: Persian that a person reads | `gpt-4o-mini` |
| `LLM_MODEL_READ` | `read`: text into structured facts | `openai/gpt-4.1-mini` |
| `LLM_MODEL_VISION` | `vision`: photos into labels | `openai/gpt-4.1-mini` |
| `LLM_MODEL_EMBED` | `embed`: text into vectors | `openai/text-embedding-3-small` |

With a key from OpenAI the defaults work as they are: its own address gets the names
without `openai/` in front. Any other gateway gets them exactly as written, so set all
four to names it lists.

The panel's AI screen can override a model, set the daily limit, switch an agent off
and test the connection. It shows whether a key is set and never shows the key.

## The six agents

| Agent | Starts | Reads | Writes |
|---|---|---|---|
| **Listing reader** [`listing_reader.py`](../app/ai/listing_reader.py) | every 2 minutes, 50 listings at a time | title, description, the scraped fields | `properties.ai_facts` |
| **Meaning search** [`embeddings.py`](../app/ai/embeddings.py) | every 3 minutes, 200 listings at a time | the same text, without the price | `properties.ai_embedding` and a duplicate flag |
| **Photo tagger** [`photo_tagger.py`](../app/ai/photo_tagger.py) | every 5 minutes, 30 listings at a time | the first 3 photos, shrunk to 512 pixels, and the title | `properties.ai_photo_tags` |
| **Need parser** [`need_parser.py`](../app/ai/need_parser.py) | when a consultant asks, or a portal request becomes a customer | what the customer said | nothing by itself |
| **Match explainer** [`match_service.py`](../app/services/match_service.py) | when a list of matches opens | the listings on the list and the customer's criteria | nothing, the sentence is shown and gone |
| **Office assistant** [`assistant.py`](../app/ai/assistant.py) | when somebody writes to the Telegram bot | a question, and what its tools return | the question and answer, in `ai_chats` |

### Listing reader

Divar's form has no field for most of what matters, so owners write it in the text:
the kind of deed, that the deposit can be traded for rent, that the flat is empty,
that they would swap for a car. The reader turns this into facts, each with a
confidence between 0 and 1. The answer has to fit a fixed schema. Something the text
does not say comes back as unknown.

**A scraped field always beats a fact.** `effective()` uses the facts to fill gaps.
The one exception is the kind of property: when the reader is at least 80% sure that
an ad filed as a shop is a house, matching treats it as a house.

### Meaning search

Each listing becomes a vector. A search such as «خانهٔ حیاط‌دار برای کافه» is turned
into a vector too, and the nearest listings come back after the same checks on city,
deal and price as every other search.

The same vectors find a flat that was posted twice. Two ads are flagged as one when
all of these hold: the same city and deal type, the same district (or no district on
either), a similarity of 0.95 or more, and prices within 5% of each other. **They are
flagged and never merged.** A person decides.

The vectors are stored as JSON and compared with NumPy, so PostgreSQL needs no
extension.

### Photo tagger

It answers from a fixed vocabulary: renovated, normal, old or under construction;
furnished or empty; which rooms are visible; whether a picture is a floor plan or a
text card; the agency name on a watermark; and the quality of the photography. "I
cannot tell from these photos" is a valid answer.

### Need parser

A consultant types what the customer said on the phone, and the form fills itself.
It only touches empty fields, and nothing is saved until the consultant saves. It
reads Persian amounts such as <span dir="rtl">«۲ میلیارد و ۵۰۰ میلیون»</span> in its own code, so a model
that answers with words instead of a number is corrected, not refused.

A request from the customer portal goes through the same agent once, when it becomes
a customer: what the visitor wrote fills the fields the portal form left blank.

### Match explainer

The order of a match list is decided by plain arithmetic in `match_service.py`. The
model gets the finished score and writes one Persian line that explains it. If the
model is slow, off or wrong, the list is the same and the line is missing.

### Office assistant

The assistant answers in the Telegram chats that receive the backups, and in no
other chat. The owner can also ask from the panel's AI screen. The model may call six
tools, at most four rounds of them per question:

| Tool | What it returns |
|---|---|
| `count_listings` | how many active listings fit a filter, and five examples |
| `search_listings` | listings found by meaning |
| `queue_status` | calls due, matches waiting, price drops, today's listings |
| `customers` | customers with their wishes and how many matches wait |
| `property` | one listing by its number |
| `today_digest` | the morning digest |

**Every tool only reads.** Its instructions tell it to use only what the tools
return and to say «نمی‌دانم» when none of them holds the answer. A phone number is
never part of a tool's result. The panel says where to find it instead.

Its Persian instructions name the office and its city. They are in `PERSONA`, at the
top of `assistant.py`. Change them for another office.

## One door to the model

Nothing talks to the gateway except [`app/services/llm.py`](../app/services/llm.py).

```mermaid
flowchart LR
    A["An agent"] --> G{"Key set, switch on,<br/>under today's limit?"}
    G -->|"no"| S["The agent stops<br/>the panel says why"]
    G -->|"yes"| M["Gateway"]
    M --> C{"Does the answer<br/>fit the schema?"}
    C -->|"no, first time"| R["Ask once more<br/>and say what was wrong"]
    R --> M
    C -->|"no, second time"| X["Give up on this one"]
    C -->|"yes"| W["Hand it to the agent"]
    M --> L[("ai_usage<br/>one row for every call")]
```

- A call may take 40 seconds. A request a person waits for has less: 25 seconds.
- Models that think before they answer get more room and up to 90 seconds.
- A broken connection is tried once more. Any other error is recorded and reported.
- An agent that fails never breaks the screen it helps. The listing, the match list
  and the form work without it.

`MATCH_ENGINE=0` stops the background agents together with the match engine.

## What leaves your server

`mask_pii()` replaces mobile numbers, landlines and e-mail addresses before text is
sent. It knows Persian digits, Latin digits and `+98`.
[`test_ai_core.py`](../tests/test_ai_core.py) covers it.

| Agent | Sent to the gateway | Stays home |
|---|---|---|
| Listing reader, meaning search | title, description, area, rooms, district, and for the reader the scraped facts | phone numbers, e-mail addresses |
| Photo tagger | up to three small photos and the title | the other photos |
| Need parser | the customer's words, the city and the deal type | phone numbers, e-mail addresses |
| Match explainer | titles, prices, districts and the customer's criteria | phone numbers, e-mail addresses |
| Office assistant | the question and the tools' results | phone numbers, e-mail addresses |

Two things are **not** masked, so decide whether they are acceptable to you:

- **Names.** The assistant's `customers` tool returns the names of customers and
  consultants, and people write names into descriptions.
- **Pictures.** A phone number printed on a photo is part of the photo.

If that is too much, switch off the assistant and the photo tagger in the panel, or
point `LLM_BASE_URL` at a model you run yourself.

## Money

Every call writes one row to `ai_usage`: which agent, which model, how many tokens,
the price, how long it took and whether it worked. The panel adds it up for today,
for the month and for each agent.

**The price comes from the gateway's answer**, from the `cost` field in the reply. Some
do not send one, OpenAI's own API among them. There the price is an estimate: one dollar
for a million tokens, which is a little above what the default models cost. Set
`LLM_PRICE_PER_MILLION` to the price of yours, or to `0` for a model you run yourself.

The limit is 2 dollars a day until you change it in the panel. When it is reached,
the agents stop until midnight in Tehran. The panel's test button still works.

## Choosing a model

No public benchmark covers Persian property ads, so the repository can measure on
your own listings:

1. Print a sheet of listings beside the reader's facts:

   ```bash
   python scripts/ai_label_sheet.py -n 30 > labels.md
   ```

2. Let somebody who knows the market correct them, and save the corrected fields as
   `labels.json`. The header of
   [`ai_bakeoff.py`](../scripts/ai_bakeoff.py) shows the format.

3. Run the same prompt through the models you are considering:

   ```bash
   python scripts/ai_bakeoff.py labels.json z-ai/glm-5.3-flash openai/gpt-4.1-mini
   ```

The result lists, for each field, how often each model agreed with the person.
Nothing is stored on the listings, and the calls appear in the ledger as `bakeoff`.

## Adding an agent

1. Write it in `app/ai/`, and call `llm.chat(job, messages, agent="…")` or
   `llm.embed(…)`. Do not open a connection of your own: the limit, the masking and
   the ledger live behind those two functions.
2. Pass a Pydantic schema for anything structured, and give it a way to say "I do
   not know".
3. Mask text with `llm.mask_pii()` where you build the prompt. `llm.embed()` does it
   for you.
4. Add its name to `AGENTS` in `llm.py`, so it gets a switch, and a card in
   [`app/api/routes/ai.py`](../app/api/routes/ai.py).
5. If it runs in the background, start its loop in `lifespan` in `app/main.py`.

How the first four were designed is written down in
[`design-notes/`](design-notes): the [listing reader](design-notes/ai-listing-reader.md),
the [embeddings](design-notes/ai-embeddings.md), the
[need parser](design-notes/ai-need-parser.md) and the
[photo tagger](design-notes/ai-photo-tagger.md).
