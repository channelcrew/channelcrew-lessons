# Contributing

Thank you. Small, focused changes are easiest to accept. For a larger idea, open an issue first.

## Set up

Put `channelcrew-core` in the folder next to this one. You also need ffmpeg and Docker. Then:

    python -m venv .venv
    .venv/bin/pip install -e ../channelcrew-core -e ".[dev]"      # Windows: .venv\Scripts\pip
    .venv/bin/python -m pytest

## Rules

- Add a test for what you change. Tests must never contact a real service.
- Never commit keys, tokens, account names or personal data. Use placeholders such as `@your_channel`.
- No feature that breaks a platform's rules, fakes engagement, or runs Instagram through a browser.
- Anything that automates another site must be off by default and explained in `WARNINGS.md`.
- Docs must separate what works today from what is planned.
- The container must stay sealed. No change may share a folder, the network or a key with it, and no setting may switch it off.
- A starter course must follow the teaching rule, and its facts must match the language's official documentation.
- Write in plain language.
