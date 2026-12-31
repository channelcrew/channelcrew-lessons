# Get a Gemini key

Only needed for `channelcrew-lessons draft --ai`. The key is yours, and so are its limits and any costs.

Checked against Google's pages on 31 December 2026. Google changes its pages often: if a name differs, look for the closest
match. These steps were written from the documentation and have not been walked through with a new account.

## Before you start

- You must be **18 or older**, and your country must be on [Google's list](https://aistudio.google.com/docs/available-regions).
- With the **free** tier, Google may use what you send to improve its products, and people may read it. Don't put
  anything private in a course or lesson. In the EU, Switzerland and the UK, Google applies its stricter paid terms to this.
- Read [Google's terms](https://aistudio.google.com/docs/terms) and decide if they fit your use.

## 1. Make the key

1. Open https://aistudio.google.com/api-keys and sign in with your Google account.
2. Accept the terms. New users get a project and a first key automatically.
3. Otherwise choose **Create API key**. If you use Google Cloud already, first import a project under
   **Dashboard > Projects > Import projects**.
4. Copy the key.

New keys only work for Gemini. If you use an older key without limits, Google rejects it: choose **Add restrictions** and
**Restrict to Gemini API only** on the same page.

## 2. Save it

1. Run `channelcrew init`. It shows where your `.env` file is and never overwrites it.
2. Open `.env` in a text editor. Fill in this line with your key, or add it if it is missing:

       GEMINI_API_KEY=YOUR_GEMINI_KEY

If you set the same name as a system variable, that one is used instead.

## 3. Try it

    channelcrew-lessons draft python --ai

A new key can need a minute before it works. One draft uses 2 to 6 requests.

## Limits and costs

Free limits differ per model and change. See yours at https://aistudio.google.com/rate-limit. When one model is used up, the
next one in your [settings](../config.md) is tried. Daily limits start again at midnight Pacific time.

If you switch on billing for your Google project, requests can cost money. Set a budget alert first.

## If something goes wrong

| Message | What to do |
|---|---|
| `Missing GEMINI_API_KEY in .env` | Repeat step 2. Check that the file is in your `channelcrew` folder |
| `Google refused the key` | Wait a minute. Then check that you copied the whole key and that it may use the Gemini API |
| `the free limit of this model is used up for now` | Wait until tomorrow, or write the lesson yourself |
| `this model does not exist any more` | Put a current model name in `ai_models`. See [settings](../config.md) |

## If the key leaks

Make a new key, put it in `.env`, then delete the old one on the same page. Do it at once, also if you deleted the
screenshot or post: others may have copied it.
