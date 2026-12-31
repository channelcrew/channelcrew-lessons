# Security

**Report a problem privately:** open the **Security** tab of this project on GitHub and choose
**Report a vulnerability**. Please don't open a public issue for it. A way out of the container is the most important kind.

## How lesson code is contained

Each code box runs in its own new Docker container, which is deleted afterwards. It has no network, shares no folder with your
computer, runs without administrator rights on a read-only system, receives none of your keys, and is stopped when it uses too
much time, memory, processes or output. There is no setting to switch this off.

## What is stored, and where

Everything stays in your `channelcrew` folder: `courses/`, `lessons/`, the narrator in `models/`, your key in `.env`.

| What | Goes to |
|---|---|
| Container images | Downloaded from Docker Hub when you run `languages install` |
| Narrator | Downloaded once from its GitHub page, and refused if it is not exactly the expected file |
| `draft --ai` only | The lesson plan, the draft and any title advice you saved with channelcrew-insights are sent to Google with your key. The key travels in a header, never in the address |
| `reel` only | The video goes to Instagram after you say yes |

Never share your `.env` file. If a key leaks, delete it on the page where you made it and make a new one.

Only the newest version gets fixes.
