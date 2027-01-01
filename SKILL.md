---
name: 3d-sentence-reel
description: Turns one ordinary talking video into a vertical 9:16 reel where the speaker is cut out in black and white, every sentence gets its own 3D object made in Blender, the words appear at the moment they are spoken, and the background changes colour with each scene. Use when the user says "make this video in the 3D reel style", "one 3D object per sentence", "3d-sentence-reel", "بەو سکیلە دروستی بکە", "بە ستایلی سێ ڕەهەندی", or hands over a talking clip and asks for this look. Works for Kurdish (Sorani), Arabic and left-to-right languages.
---

# 3D sentence reel

One talking clip in, one finished 1080x1920, 30 fps MP4 out. The user only talks; you do every step. Answer in the user's language.

`SKILL` below means the folder this file is in. Use `python` or `python3`, whichever exists.

## 1. Check the tools once

Run `python SKILL/scripts/make.py check`. It lists what is missing. Ask before installing anything, then install it:

- Node.js 18+, Python 3.10+, ffmpeg
- `pip install rembg onnxruntime opencv-python-headless numpy`
- Blender 4.2 or newer, free, only from blender.org. If it is not found, set the environment variable `BLENDER` to the full path of the program.

Keep the job folder on the drive the user prefers. A 30 second reel needs about 2 GB while working.

## 2. Ask only what you cannot find out

- The clip (vertical, 10 to 60 seconds, one speaker, clear sound).
- The name and website for the end card, and a palette: `olive`, `gold` or `navy`, or their own colours.
- Whether the speaker agreed to be used, when it is someone other than the user.

## 3. Get the words and their times

1. Transcribe with word timestamps (faster-whisper, or ElevenLabs Speech to Text if the user has it).
2. **Kurdish is often heard wrongly.** Show the whole text to the user and have them correct it before you design anything. Check names, numbers and religious text twice. If a word is unclear, leave it out or ask. Never guess, and never change what the speaker said.

## 4. Plan the scenes, then write reel.json

`python SKILL/scripts/make.py new <job folder>` creates the job. Copy the clip in as `clip.mp4` and fill in `reel.json`. All fields are in `references/reel-json.md`.

- One scene per sentence, 2.5 to 5 seconds each. Alternate `dark` and `light` grounds.
- Each scene has at most three lines: a small `soft` line, one big `hero` line, a small `accent` line.
- Choose the object from the meaning: freedom or forgiveness is a chain that snaps, progress is stairs, unity is a rope, growth is a tree, protection is a covered candle, success is a flag, money is stacked coins.
- Set `hit` to the second when the key word is spoken. The object does its main action exactly then.
- Show the speaker in the first scene and in about half of the others.
- No ready object fits? Write a small one, see `references/custom-object.md`.

Show the user the plan as a short list (sentence, object, colour) and get a yes before the long render.

## 5. Build

1. `python SKILL/scripts/make.py build <job folder> --draft` gives a fast, rough version in `out/draft.mp4`.
2. Look at `out/draft-sheet.jpg` yourself. Check: text inside the frame, nothing covering the face, no wrong word, each object visible and finished by the end of its scene.
3. Fix, then run it again without `--draft`. Finished frames are kept, so an interrupted build continues where it stopped.
4. Send `out/reel.mp4`. Say what you checked, and that you cannot hear the sound yourself.

After editing a scene's times or object, only that object is rendered again. Use `--fresh` to redo everything.

## 6. Change by talking

The first version is never the last. The user says the second and the change ("at second 8 this word is wrong", "olive instead of yellow"). Edit `reel.json` and build again.

## Rules

- Take the style, never another person's logo, pictures, music or voice.
- Get permission from any person who appears in the clip.
- Keep the real voice. Effects stay under it, and no music is added unless the user gives a track they may use.
- Remotion is free for individuals and small teams. Larger companies need a licence from remotion.dev.
