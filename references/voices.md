# Voices, accents and languages

## Providers

Set `"provider"` on each voice. Voices with different providers can share one video, even one scene; clips are resampled to mono 44.1 kHz and loudness-normalised per scene at record time.

| Provider | Key | Models / voices | Timings | Notes |
|---|---|---|---|---|
| `openrouter` (default) | `OPENROUTER_API_KEY` | `elevenlabs/eleven-multilingual-v2` (default), `elevenlabs/eleven-v3`, `elevenlabs/eleven-flash-v2.5`; non-ElevenLabs models such as `openai/gpt-4o-mini-tts` | Character (ElevenLabs models); word or none for others | One key for many vendors. Premade ElevenLabs voices work by ID; your own cloned voices need BYOK. For non-ElevenLabs models the script asks for word timings; set `"timestamps": false` on the voice if a model rejects that. Billed per character. |
| `elevenlabs` | `ELEVENLABS_API_KEY` | Same voices and models (underscore names, or let the script convert) | Character | Direct API. Also powers the live `demo.py voices` list. |
| `deepgram` | `DEEPGRAM_API_KEY` | Aura-2 voices, e.g. `aura-2-thalia-en` (put it in `"voice"`) | None, so it is aligned | Fast and cheap, a narrower range of emotion. No speed or style controls. |
| `openai` | `OPENAI_API_KEY` | `gpt-4o-mini-tts-2025-12-15` (default); voices `marin`, `cedar`, `alloy`, `coral`, `nova`, `onyx`, `sage`… | None, so it is aligned | Steer tone with `"instructions"` ("calm, friendly product walkthrough"). Plain `gpt-4o-mini-tts` and `tts-1` shut down 2027-01-06. |

```json
"voices": {
  "narrator": {"provider": "openrouter", "voice": "XrExE9yKIg1WjnnlVkGX", "speed": 0.97},
  "client":   {"provider": "deepgram",   "voice": "aura-2-draco-en"},
  "guide":    {"provider": "openai",     "voice": "marin", "instructions": "Warm, unhurried product walkthrough."}
}
```

Missing keys stop the run with a message that says where to get one. HTTP 401 means a bad key, 402 means no credits, 429 means rate limited. 429 and 5xx errors are retried 3 times with backoff.

## Alignment (providers without character timings)

Cues and captions need a time for every character. Deepgram and OpenAI return audio only, so the script measures it afterwards. Set the top-level `"align"`:

| Value | What it does |
|---|---|
| `"auto"` (default) | Deepgram if `DEEPGRAM_API_KEY` is set, else faster-whisper if installed, else estimate |
| `"deepgram"` | Deepgram speech-to-text (nova-3) word times, fuzzy-matched to the script. About $0.004 a minute. |
| `"whisper"` | Local `faster-whisper` (`pip install faster-whisper`; model from `WHISPER_MODEL`, default `base`) |
| `"estimate"` | Spreads time by syllables, with pauses at punctuation. Prints a warning; cues can drift by a few hundred ms. |

Word times are matched to your text even when the recogniser writes "20" for "twenty"; unmatched words are interpolated. Changing `align` re-voices.

## Pronunciation

Top-level `"pronounce"` rewrites whole words in the text sent to the voice only. Captions and cue phrases keep the written words, and the timings map back onto them.

```json
"pronounce": {"PieCyfer": "Pie Cyfer", "SQL": "sequel", "24/7": "twenty four seven", "ICP": "I C P"}
```

So you no longer need to spell numbers or acronyms out in `say`. Keys are case-sensitive and match whole words. `display` still works for caption-only rewrites. Changing `pronounce` re-voices every scene.

## Pauses

Put `[pause 0.5]` (seconds) or `[pause]` (0.6 s) in `say`, or leave a blank line (`\n\n`, a paragraph break = 0.5 s). The marker is removed from the captions and the cue text; that much silence is inserted and later timings shift. A pause at the very start of a line is ignored.

With ElevenLabs v2 / turbo / flash models (provider `elevenlabs`, or `openrouter` with an `elevenlabs/` model) the whole line stays **one request** and each pause becomes `<break time="0.5s" />`, so the sentence keeps one intonation instead of sounding assembled. The break tag's timings are folded back onto the written text, so cues and captions are unaffected. Pauses over 3 s, `eleven_v3`/`eleven_v4` (which ignore break tags: a `<break>` measured 0.49 s for 0.8 s and its text came back in the timings) and other providers split the line into separate calls joined with exact silence; with those, put pauses at sentence boundaries. (Break tags through OpenRouter are passed in the text and assumed to reach ElevenLabs unchanged; verified only on the direct `elevenlabs` provider.)

For a natural read: write full stops, not ellipses, between ideas. `voice` then shortens the model's own pauses to 0.3 s between sentences and 0.22 s at commas, and trims leading and trailing silence, so seams and timings are tight (`"tighten": false` at the top level keeps the raw takes; scripted `[pause]`s and line gaps are never shortened). Use `[pause]` only for a deliberate beat, such as before a reveal.

```json
"say": "Select twenty candidates. [pause 0.8] Now one click updates them all."
```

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

Deepgram Aura-2 accents: American (thalia, andromeda, helena, luna, asteria, apollo, arcas, aries, orpheus, zeus), British (`aura-2-pandora-en` f, `aura-2-draco-en` m), Australian (`aura-2-theia-en` f, `aura-2-hyperion-en` m), Filipino (`aura-2-amalthea-en` f), plus Spanish, French and German voices. Run `demo.py voices` for the full list.

## Recommended picks

| Use | Voice |
|---|---|
| Default client demo narrator | Matilda (ElevenLabs, via `openrouter`) |
| British narrator | Daniel or Alice (ElevenLabs); `aura-2-draco-en` on a budget |
| Second voice for a dialogue | Jessica or Chris (ElevenLabs), or a Deepgram voice of the other gender |
| Cheapest drafts | Deepgram Aura-2 with `"align": "deepgram"` |
| Tone you describe in words | OpenAI `marin` / `cedar` with `instructions` |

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
- Each line passes the neighbouring text to the model (`previous_text` / `next_text`) for natural intonation (not on `eleven_v3`, which rejects them; `eleven_v4` accepts them).

### eleven_multilingual_v2 vs eleven_v3 / eleven_v4

All return per-character timings from `/with-timestamps` (checked 2026-12), so any works with cues and captions.
The default stays `eleven_multilingual_v2`: it accepts `previous_text`/`next_text` continuity and `<break>` tags, so
scenes flow into each other and pauses don't split a sentence. `eleven_v4` (`"model": "eleven_v4"`, or the half-price
`eleven_v4_turbo`) and `eleven_v3` are more expressive and take **audio tags** in square brackets, but no break tags
(pauses become separate requests with exact silence), and v3 has no continuity between requests.

- Tags go straight into `say`: `"[confident] Mark shipped. [pleased] All five go out."`. They are spoken only on v3/v4,
  dropped for every other model, and never appear in captions, cue matching or timings (the returned tag characters
  are mapped away).
- One direction per scene: `"direction": "Warm, unhurried product walkthrough"` on the scene is sent as a leading tag
  with its first request on v3/v4, and ignored elsewhere.
- v4 measured livelier with shorter pauses, but its pitch sat ~30 Hz higher on the same voice ID: listen before
  switching a client video, and keep one model per film.

## Languages and accents

- `eleven-multilingual-v2`, `eleven-v3` and `eleven-v4` speak 29+ languages. Write the narration in the target language and set `"language": "es"` (ISO 639-1) on the voice to pin pronunciation.
- The accent comes from the voice, not the language setting. A British voice reading Spanish will sound like a British speaker of Spanish. For a native accent, pick a native voice from the library.
- For a second-language version of the same video: copy the storyboard, translate `say`, change cue phrases to the translated words, pick a voice, and run `check` again (cues fail loudly if a phrase is missing).

## Tuning

| Setting | Default | Effect |
|---|---|---|
| `speed` | model default | 1.0 sounds most natural; 0.95 for dense UI, never below 0.85. (Not on v4 models.) |
| `stability` | 0.5 | 0.5 keeps sentence pauses short (0.4 drifted to 0.6–0.85 s, measured); drop to 0.4 for a livelier read. `eleven_v3` only accepts 0.0, 0.5 or 1.0; v4 gets the same. |
| `similarity` | 0.75 | How closely it sticks to the original voice. |
| `style` | 0.1 | A little warmth. Above 0.3 starts to sound performed. |
| `speaker_boost` | true | ElevenLabs `use_speaker_boost`. |
| `seed` | 4242 | Same text + seed gives near-identical audio on re-generation. |

Changing any voice setting re-voices the scenes that use it on the next `voice` run (the cache key includes the voice config).
