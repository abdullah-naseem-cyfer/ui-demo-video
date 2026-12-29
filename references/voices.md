# Voices, accents and languages

## Providers

| Provider | Key | Notes |
|---|---|---|
| `openrouter` (default) | `OPENROUTER_API_KEY` | `POST https://openrouter.ai/api/v1/audio/speech`. Models: `elevenlabs/eleven-multilingual-v2` (default, steady narration), `elevenlabs/eleven-v3` (more expressive, 5,000-char limit per line), `elevenlabs/eleven-v4`, `elevenlabs/eleven-v4-turbo` (no speed control). Premade voices work by name or ID. Voices cloned or designed in your own ElevenLabs account need your ElevenLabs key added to OpenRouter (BYOK). Billed per character; check the model page for the current price. |
| `elevenlabs` | `ELEVENLABS_API_KEY` | Direct API. Same voices and models (use the underscore model names or let the script convert). Needed for `demo.py voices`. |

Both return per-character timings, which the cues and captions depend on.

## Premade voices (verified list)

Use the voice ID in `"voice"`. Run `demo.py voices` to see the current list for your account (it includes any voices you've added from the ElevenLabs library, with their accents).

| Voice ID | Name | Gender | Accent | Good for |
|---|---|---|---|---|
| `XrExE9yKIg1WjnnlVkGX` | Matilda | female | American | **Default narrator.** Knowledgeable, professional. |
| `hpp4J3VqNfWAUOO0d1Us` | Bella | female | American | Bright, professional narration |
| `EXAVITQu4vr4xnSDxMaL` | Sarah | female | American | Mature, reassuring |
| `Xb7hH8MSUJpSbSDYk0k2` | Alice | female | British | Clear, educational narration |
| `pFZP5JQG7iQjIQuC4Bku` | Lily | female | British | Warm, velvety narration |
| `cgSgspJ2msm6clMCkdW9` | Jessica | female | American | Playful, conversational (good second voice) |
| `FGY2WhTYpPnrIDTdsKH5` | Laura | female | American | Young, enthusiastic |
| `onwK4e9ZLuTAKqWW03F9` | Daniel | male | British | Steady broadcaster narration |
| `JBFqnCBsd6RMkjVDRZzb` | George | male | British | Warm storyteller |
| `cjVigY5qzO86Huf0OWal` | Eric | male | American | Smooth, trustworthy |
| `iP95p4xoKVk53GoZ742B` | Chris | male | American | Down-to-earth, conversational |
| `nPczCjzI2devNBz1zQrb` | Brian | male | American | Deep, resonant |
| `IKne3meq5aSn9XLyUdCD` | Charlie | male | Australian | Confident, conversational |
| `CwhRBWXzGAHq8TQ4Fs17` | Roger | male | American | Laid-back, casual |
| `bIHbv24MWmeRgasZH58o` | Will | male | American | Relaxed, optimistic |
| `pqHfZKP75CvOlQylNhV4` | Bill | male | American | Older, wise (ads) |
| `SAz9YHcvj6GT2YYXdXww` | River | neutral | American | Relaxed, neutral |

For other accents (Indian, Irish, Scottish, South African, regional US, and so on), pick a voice from the ElevenLabs Voice Library, add it to your account, then use its voice ID. Library voices need the `elevenlabs` provider or BYOK on OpenRouter.

## Several voices in one video

- Define each voice once under `voices`, then use `"voice"` on a scene, or `"lines"` for several voices in one scene:

```json
"lines": [
  {"voice": "client", "say": "Where did all the buttons go?"},
  {"say": "They wait until you select someone."}
]
```

- Lines are generated separately, joined with `line_gap` seconds of silence (default 0.35), and loudness-normalised per scene, so different voices sit at the same level.
- Cue phrases are matched against all lines joined with spaces, so you can cue to any line.
- Each line passes the neighbouring text to the model (`previous_text` / `next_text`) for natural intonation.

## Languages and accents

- `eleven-multilingual-v2`, `eleven-v3` and `eleven-v4` speak 29+ languages. Write the narration in the target language and set `"language": "es"` (ISO 639-1) on the voice to pin pronunciation.
- The accent comes from the voice, not the language setting. A British voice reading Spanish will sound like a British speaker of Spanish. For a native accent, pick a native voice from the library.
- For a second-language version of the same video: copy the storyboard, translate `say`, change cue phrases to the translated words, pick a voice, and run `check` again (cues fail loudly if a phrase is missing).

## Tuning

| Setting | Default | Effect |
|---|---|---|
| `speed` | model default | 0.9–1.0 suits narration. Slower for dense UI, never below 0.85. (Not on v4 models.) |
| `stability` | 0.5 | Higher is calmer and more uniform; lower is more expressive and less predictable. |
| `similarity` | 0.75 | How closely it sticks to the original voice. |
| `style` | 0 | Adds exaggeration; keep at 0 for product demos. |
| `seed` | 4242 | Same text + seed gives near-identical audio on re-generation. |

Changing any voice setting re-voices the scenes that use it on the next `voice` run (the cache key includes the voice config).
