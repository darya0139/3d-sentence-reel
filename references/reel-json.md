# reel.json

All times are seconds on the clip's own clock.

```json
{
  "video": "clip.mp4",
  "end": 12.4,
  "palette": "olive",
  "font": null,
  "speaker": { "gray": true, "cropBottom": 0.0 },
  "brand": { "credit": "دیزاین و مۆنتاژ", "name": "Your Name", "site": "yoursite.com" },
  "scenes": [
    {
      "at": 0,
      "ground": "dark",
      "speaker": 0.8,
      "text": [{ "lines": [
        { "tone": "soft",   "words": [[0.6, "یەکەم"], [0.9, "وشە"]] },
        { "tone": "hero",   "words": [[1.4, "گەورە"]] },
        { "tone": "accent", "words": [[2.0, "کۆتایی"]] }
      ] }]
    },
    { "at": 3.6, "ground": "light", "object": "chain", "hit": 4.4,
      "text": [{ "lines": [{ "tone": "hero", "words": [[4.3, "ئازادی"]] }] }] }
  ]
}
```

| Field | Meaning |
|---|---|
| `end` | When the talking stops. A two second end card with `brand` follows. |
| `palette` | `olive`, `gold`, `navy`, or an object with the same keys as in `template/src/palettes.ts` |
| `font` | `null` uses Vazirmatn (free, has every Kurdish letter). Or the name of a `.ttf` in the job's `public` folder. |
| `speaker.gray` | `false` keeps the speaker in colour |
| `speaker.cropBottom` | Part of the clip cut off at the bottom, for example `0.12` to hide a table |
| `at` | Start of the scene. The first scene starts at 0. |
| `ground` | `dark`, `light` or `ember` |
| `speaker` (scene) | Width of the cut-out speaker, `0.5` to `0.9` of the frame. Leave out to hide. |
| `object` | `chain`, `stairs`, `beads`, `flag`, `rope`, `tree`, `candle`, or a file in the job folder such as `coins.py` |
| `hit` | Second of the object's main action |
| `objectTop`, `objectLeft`, `objectWidth` | Move or size the object. Defaults 700, 0, 1080 in a 1080x1920 frame. |
| `top` | Top of the text, default 205 |
| `text[].until` | Needed only when a scene has two groups of text: the first leaves at this second |
| `tone` | `soft` small, `hero` big, `accent` coloured. Long lines shrink by themselves. |

Natural length of each object from its start to its `hit`: chain 0.9, stairs 1.0, beads 1.0, coins 1.2, tree 2.0, flag 2.2, candle 2.9, rope 3.3 seconds. Other lengths work, the movement is only faster or slower.
