# Documentation

## For the people who use the panel

These pages are in Persian, like the panel itself.

| Page | What it answers |
|---|---|
| [راهنمای پنل](guide.fa.md) | How do I do my daily work with it? Every screen, one by one. |
| [نصب و راه‌اندازی](install.fa.md) | How do I get it running, on my computer or for an office? |
| [بازیابی فاجعه](DR.fa.md) | The server is gone. What now? |
| [رلهٔ تلگرام](../deploy/telegram-relay/README.fa.md) | The server cannot reach Telegram. How do the backups get there? |

## For developers

| Page | What it answers |
|---|---|
| [Architecture](architecture.md) | How do the parts fit, and what happens during a scrape? |
| [AI agents](ai-agents.md) | What does each agent read, write and cost? |
| [API](api.md) | How do I call it, and who may call what? |
| [Configuration](configuration.md) | What does this setting do, and what is its default? |
| [Development](development.md) | How do I run the tests, and where does my change belong? |

## For whoever runs the server

| Page | What it answers |
|---|---|
| [Operations](operations.md) | How do I install it, back it up and bring it back? |
| [Secrets](SECRETS.md) | Where does a password or a key belong, and how do I change one? |
| [SMS forwarder](sms-forwarder.md) | How do login codes get from an office phone to the browser? |

## Design notes

They explain why something works the way it does. Four were written while an AI agent was
being built, one before the live demo was. Where a note and the code disagree, the code is
right.

- [The listing reader](design-notes/ai-listing-reader.md)
- [The need parser](design-notes/ai-need-parser.md)
- [Meaning search](design-notes/ai-embeddings.md)
- [The photo tagger](design-notes/ai-photo-tagger.md)
- [The live demo](design-notes/pages-demo.md)
