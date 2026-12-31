# Set up channelcrew-lessons

You need **Python 3.10 or newer**, **ffmpeg** (a free video tool) and **Docker** (it runs the lesson code safely).

| System | ffmpeg | Docker |
|---|---|---|
| Ubuntu, Debian | `sudo apt install ffmpeg` | https://docs.docker.com/engine/install/ |
| Windows | `winget install Gyan.FFmpeg`, then open a new terminal | https://docs.docker.com/desktop/setup/install/windows-install/ (keep Linux containers) |
| macOS | `brew install ffmpeg` | https://docs.docker.com/desktop/setup/install/mac-install/ |

Docker Desktop is free for personal use and small businesses; read its terms.

| System | Status |
|---|---|
| Linux | Tested by hand and automatically |
| Windows | Automatic tests only, without the containers; nobody has walked through these steps by hand yet |
| macOS | Not tested |

## Linux and macOS

    python3 -m venv ~/channelcrew/venv
    ~/channelcrew/venv/bin/pip install https://github.com/channelcrew/channelcrew-core/archive/refs/heads/main.zip https://github.com/channelcrew/channelcrew-lessons/archive/refs/heads/main.zip
    ~/channelcrew/venv/bin/channelcrew-lessons languages install python

On Ubuntu or Debian, if the first line fails: `sudo apt install python3-venv`.

## Windows (PowerShell)

Install Python from https://www.python.org/downloads/ first, and start Docker Desktop. Then:

    py -m venv "$HOME\channelcrew\venv"
    & "$HOME\channelcrew\venv\Scripts\pip.exe" install https://github.com/channelcrew/channelcrew-core/archive/refs/heads/main.zip https://github.com/channelcrew/channelcrew-lessons/archive/refs/heads/main.zip
    & "$HOME\channelcrew\venv\Scripts\channelcrew-lessons.exe" languages install python

## Narrator

The voice is made on your own computer. The first video downloads about 350 MB.

- Linux and macOS: `~/channelcrew/venv/bin/pip install kokoro-onnx`
- Windows: `& "$HOME\channelcrew\venv\Scripts\pip.exe" install kokoro-onnx`

Don't want one? Put this in `config.yaml`. The video is then silent, with the text as captions:

```yaml
lessons:
  voice: none
```

## Keys

You need none to start. See [which keys are for what](keys/README.md).

## Shorter commands

The guides write `channelcrew-lessons ...` without the folder. For that to work, switch the environment on
once in each new terminal:

- Linux and macOS: `source ~/channelcrew/venv/bin/activate`
- Windows: `& "$HOME\channelcrew\venv\Scripts\Activate.ps1"`

If Windows refuses to run that script, keep using the full path instead.

## Update

Run the `pip install` line again with `--upgrade --force-reinstall` after `install`.

## Remove

Delete the `venv` folder. Your courses, lessons, keys and database stay in the `channelcrew` folder until you
delete that too. Remove the language images with `docker image rm`.
