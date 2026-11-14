# ASCII Christmas Tree

A rotating 3D ASCII Christmas tree with twinkling lights, a sparkling star,
falling snow, and presents. Built with Python, NumPy, and Pygame.

[![Animated Christmas tree](docs/preview.gif)](christmas_tree.mp4)

[Watch or download the full video (MP4)](christmas_tree.mp4)

## Run

Requires Python 3.10+.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python christmas_tree.py
```

Add `--no-intro` to start with the fully decorated tree.

**Controls:** Space: pause · R: restart · S: screenshot · Esc: quit.

## Export a video

Requires FFmpeg (`brew install ffmpeg` on macOS).

```sh
python christmas_tree.py --video my_tree.mp4 --duration 20
```

Exports a silent 30 fps MP4. Add `--no-intro` to skip the build animation.
