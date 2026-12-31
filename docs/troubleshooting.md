# Troubleshooting

| Message or problem | What to do |
|---|---|
| `Docker is not installed` | See [setup](setup.md), then open a new terminal |
| `Docker is not running, or it is set to Windows containers` | Start Docker Desktop, or on Linux `sudo systemctl start docker`. On Linux it also appears if your user may not use Docker: see [Docker's guide](https://docs.docker.com/engine/install/linux-postinstall/) and [the warning](../WARNINGS.md) |
| `... is not installed yet` | Run the `languages install` line it shows |
| `could not start the container` | Restart Docker. If it stays, open an issue with the message |
| `the code fails` | The message is the language's own. Correct the code, or add `fails: true` if that is the lesson |
| `the file says it prints ...` | The real output is different. Correct what the narrator says and remove the `output` line |
| `stopped: it ran too long` | Look for an endless loop |
| `some of the example text is still in the file` | Replace everything that says YOUR |
| `lesson ... needs ..., which was not taught before it` | Move the lesson in the course, or add the idea to `assumes` |
| `these letters cannot be drawn` | Remove emoji and letters of other alphabets |
| `the narrator is not installed` | See the narrator part of [setup](setup.md) |
| `the lesson would be ... seconds` | Shorten what is said, or split the lesson |
| `ffmpeg is not installed` | See [setup](setup.md). On Windows, open a new terminal afterwards |
| Problems with a key | See the [Gemini guide](keys/gemini.md) or the [Instagram guide](https://github.com/channelcrew/channelcrew-core/blob/main/docs/keys/instagram.md) |

Still stuck? Open an issue with the command and the message. Never include keys or tokens.
