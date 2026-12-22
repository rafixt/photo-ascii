# Termux Photo ASCII 🖼️

Turn a photo into living coloured characters inside Termux.
No pygame, no OpenCV — just Python and ffmpeg.

> Termux adaptations inspired by the PHOTO-ASCII (Living ASCII) and
> Gojo-drawing projects in
> [Biswajit Sahoo's (@neutron.py) Py-animation](https://github.com/Biswajit-sahoo-code/Py-animation).
> The original idea and credit belong to the original author.

## Files

| File | What it does |
|---|---|
| `living_ascii.py` | Characters fly in from all directions and assemble into your photo, then a soft wave keeps the portrait alive |
| `gojo_sketch.py` | Draws a portrait as a colour ASCII sketch, stroke by stroke — construction lines, then face and hair, then shading. Works with any image you give it |

## Install (once)

```bash
pkg update
pkg install python ffmpeg
termux-setup-storage
```

## How to run

```bash
python living_ascii.py /sdcard/Download/photo.jpg
python gojo_sketch.py /sdcard/Download/gojo.jpg
```

Stop with **Ctrl + C**. Portrait photos look best.

## Options

```bash
python living_ascii.py photo.jpg --intro 8     # slower fly-in (seconds)
python living_ascii.py photo.jpg --no-color    # plain characters
python living_ascii.py photo.jpg --width 80    # fixed width
python gojo_sketch.py gojo.jpg --intro 20      # slower sketch (seconds)
python gojo_sketch.py gojo.jpg --intro 0       # show the finished sketch at once
```

Settings can also be edited at the top of each file
(`IMAGE_PATH`, `WIDTH`, `INTRO`, `COLOR`).

## Tips

- Shrink the Termux font (pinch to zoom out) for a sharper picture.
- A clear face on a dark background gives the best result.
- If the image is not found, run `termux-setup-storage` first.

## Differences from the originals

- The originals run on PC with pygame (mouse interaction, MP4 export).
- These versions run live in the Termux terminal; the mouse scatter is
  replaced by an automatic wave, and you supply your own image.

## Credits

- Original projects: [Py-animation](https://github.com/Biswajit-sahoo-code/Py-animation) by Biswajit Sahoo (@neutron.py)
- Termux versions rewritten with ffmpeg + pure Python.
