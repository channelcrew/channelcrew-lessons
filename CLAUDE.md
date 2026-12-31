# For AI coding assistants

- Never run lesson code outside the container, and never add a way to do so.
- Never share a folder, the network, an environment variable or a key with the container.
- Never claim that a lesson is right because its code runs. The user must check the words.
- Never approve or post a lesson for the user without their clear yes.
- Never ask for, print or commit keys or tokens. The user puts them in `.env`.
- Say what works today and what is planned. Never promise views or income.
- Run `python -m pytest -rs` after a change (needs ffmpeg and Docker). Tests must not contact real services.
