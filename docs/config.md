# Settings, courses and languages

Settings go in `config.yaml` in your `channelcrew` folder. All are optional.

| Setting under `lessons:` | Default | Meaning |
|---|---|---|
| `brand` | empty | Your channel name at the bottom, for example `"@your_channel"` |
| `voice` | am_michael | Narrator, for example `af_heart`, `af_bella` or `am_fenrir`. `none` for no narrator. [All voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) |
| `voice_language` | en-us | Must fit the voice, for example `en-gb` for British ones |
| `speed` | 1.05 | How fast it speaks |
| `max_seconds` | 95 | Longest video |
| `ai_models` | gemini-3.8-flash, gemini-3.6-flash, gemini-3.5-flash-lite | Tried in this order. [Current names](https://aistudio.google.com/docs/models) |

Daily limits and posting hours are [core settings](https://github.com/channelcrew/channelcrew-core/blob/main/docs/config.md).

## Your own course

Save it as `courses/NAME.yaml`:

```yaml
name: My Course            # shown on the video
language: python
hashtags: [mycourse]
assumes: [variables]       # what your viewers know already
lessons:
- teaches: lists
  goal: "Lists: several values in order"
  needs: [variables]
- teaches: tuples
  goal: "Tuples: a group that cannot change"
- compares: [lists, tuples]
  goal: "Lists vs tuples: when to use which"
  quiz: true               # asks the AI for a quiz
```

Add new lessons at the end. If you change a lesson's `teaches`, its file name changes too, so it counts as a new lesson.

## Add a language

```yaml
languages:
  ruby:
    name: Ruby
    image: ruby:3-slim           # a Docker image you trust
    file: lesson.rb
    run: ruby lesson.rb          # must work without internet
    comment: "#"
    keywords: [def, end, if, else, puts]
    hashtags: [ruby, learnruby]
    error: '^.*Error.*'          # which line of an error to show
```

Then: `channelcrew-lessons languages install ruby`. The image must have the programs `sh`, `head` and `timeout`. You can
also change one value of a built-in language, for example another `image`.
