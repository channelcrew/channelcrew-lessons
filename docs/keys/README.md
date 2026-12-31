# Keys: which ones, and what for

You can make lessons and upload them to YouTube by hand **without any key**.

| You want | You need | Guide |
|---|---|---|
| Write lessons yourself, make videos | Nothing | |
| AI drafts (`draft --ai`) | A Google Gemini key | [Get a Gemini key](gemini.md) |
| Post Reels to Instagram | Your own Meta app | [Connect Instagram](https://github.com/channelcrew/channelcrew-core/blob/main/docs/keys/instagram.md) |
| Upload to YouTube | Nothing: you upload the prepared kit in YouTube Studio | |

Keys belong in the `.env` file in your `channelcrew` folder and nowhere else. Never put one in `config.yaml`, a lesson, a
screenshot, a chat or on GitHub. Nobody from this project will ever ask for your keys.
