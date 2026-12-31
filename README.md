# channelcrew-lessons

Makes short vertical coding lessons for YouTube Shorts and Instagram Reels, in Python, JavaScript, Java, Go or Rust.
**Every code example is really run before it reaches the video**, so the output on screen is always the real one.

**Read [WARNINGS.md](WARNINGS.md) first.** Status: early version. It works, but expect rough edges.

Start here: [set it up](docs/setup.md), then [make your first lesson](docs/daily-use.md).

| Works today | Planned |
|---|---|
| Five languages, and your own through settings | More starter courses |
| Starter courses, checked against a teaching rule: one idea per lesson, comparisons only after both ideas were taught | Pictures and diagrams |
| Code runs in a sealed Docker container: no internet, no access to your files, strict limits | Other alphabets on screen |
| Lessons with typed code, real output, quizzes, comparisons and captions | |
| Narrator that runs on your own computer, or no narrator | |
| Optional first draft by Google's Gemini with [your own key](docs/keys/gemini.md) (not yet tried with a real key) | |
| YouTube upload kit, and Reels through Instagram's official API, after you approve | |

You can write every lesson yourself. **No AI key and no paid account is needed.**

## Commands

| Command | What it does |
|---|---|
| `channelcrew-lessons languages install python` | Downloads the container image for a language |
| `channelcrew-lessons course add python` | Copies a starter course to your folder |
| `channelcrew-lessons course show python` | Shows its lessons and checks their order |
| `channelcrew-lessons draft python` | Starts the next lesson. Add `--ai` for an AI draft |
| `channelcrew-lessons check LESSON` | Runs the code and shows what it really prints |
| `channelcrew-lessons make LESSON` | Makes the video |
| `channelcrew-lessons approve LESSON` | You watched it and it is right; makes the YouTube upload kit |
| `channelcrew-lessons posted LESSON LINK` | Saves the YouTube link |
| `channelcrew-lessons reel LESSON` | Posts it to Instagram; asks first |
| `channelcrew-lessons list` | Shows your lessons |

## Guides

[Set up](docs/setup.md) | [Keys](docs/keys/README.md) | [Daily use](docs/daily-use.md) | [Settings, courses and languages](docs/config.md) |
[Troubleshooting](docs/troubleshooting.md) | [Questions](FAQ.md) | [Limitations](LIMITATIONS.md) |
[Security](SECURITY.md) | [Contributing](CONTRIBUTING.md)

Built on the [shared core](https://github.com/channelcrew/channelcrew-core); add the other projects any time.

Licence: MIT. The included DejaVu fonts have [their own free licence](src/channelcrew_lessons/fonts/LICENSE-DejaVu.txt).
