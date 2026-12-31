# Make your first lesson

Run `channelcrew init` once, so you have your settings files. Start Docker.

## 1. Take a course

    channelcrew-lessons languages install python
    channelcrew-lessons course add python
    channelcrew-lessons course show python

Starter courses: python, javascript, java, go, rust. The file is in `courses/`. Change it as you like: one idea per lesson,
nothing used before it was taught, and "X vs Y" only after X and Y had their own lessons. The order is checked for you.

## 2. Start the next lesson

    channelcrew-lessons draft python            # an outline to fill in yourself
    channelcrew-lessons draft python --ai       # a draft by Gemini, with your own key

Either way you get a file in `lessons/`. Open it in a text editor. Each scene has something to show and something to `say`.
An AI draft can contain lines that start with `# CHECK THIS`: look at those first, but check everything.

| Scene | Shows |
|---|---|
| `title`, `outro` | One big line. The first and last scene |
| `code` | Code that types itself, then its real output. Add `fails: true` if it is meant to fail |
| `quiz` | Code and three answers, 3 seconds to think, then the right one |
| `points` | 2 to 4 short lines, one after the other |
| `compare` | Two columns |

You never write the output yourself: it comes from running the code.

## 3. Check it

    channelcrew-lessons check python-variables

This runs the code in the sealed container and shows what it prints. If your words don't match the output, change them.

## 4. Make the video, watch it, approve it

    channelcrew-lessons make python-variables
    channelcrew-lessons approve python-variables

If you change the lesson later, run `make` and `approve` again.

## 5. Post it

- **YouTube:** follow `STEPS.txt` in the upload kit, then `channelcrew-lessons posted python-variables VIDEO_LINK`.
- **Instagram:** `channelcrew-lessons reel python-variables`. Connect it once with
  [this guide](https://github.com/channelcrew/channelcrew-core/blob/main/docs/keys/instagram.md). Narrated lessons get Instagram's AI label.
