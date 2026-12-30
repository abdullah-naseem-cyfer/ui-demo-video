# Sound kit: recorded effects and stings

Read this when you plan the sound of a film (Phase 3) and when you write cues that should make a sound. The craft
rules (where sounds go, what never to do) are in `production-craft.md` §5. This file covers the bundled files: what
each one is for, how loud it is, how to ask for one, and the licences.

There is no music bed by default, and by default the only effects are soft UI clicks (`sfx.click`). Transition
whooshes (`sfx.transitions`) and the logo sting (`sfx.logo`) are off unless you turn them on. The film is voice-led:
add a sting only where the moment would feel wrong without it, which in most demos is nowhere.

## What is in `assets/sfx/`

All files are 48 kHz mono Ogg Vorbis, peak-levelled so they sit right against a voice at −16 LUFS (voice peaks about
−2 dBFS). **Play them at unity gain.** `level` below is the peak relative to the voice peak.

### Recorded, CC0

| Role | File(s) | Level | Use it for | Do not |
|---|---|---|---|---|
| `click` | `click.ogg` | −12 dB | Every real mouse click (the default click sound) | Click on a cursor *move* |
| `click_soft` | `click_soft.ogg` | −16 dB | Clicks inside a rapid run, secondary taps | |
| `key` | `key_1..4.ogg` | −18 dB | Single key presses (Enter, Tab). Several files share the role: round-robin them, ±1.5 dB random | Play the same file twice in a row |
| `type` | `type_burst.ogg` (1.6 s) | −18 dB | Typing into a field. Trim to the typing duration, fade 30 ms | Loop it audibly |
| `toggle` | `toggle.ogg` | −12 dB | Checkbox, switch, radio | |
| `tick` | `tick.ogg` | −13 dB | Selecting a row or option | |
| `drop` | `drop.ogg` | −14 dB | A card or row landing | Every item of a stagger: first and last only |
| `notify` | `notify.ogg` | −12 dB | A toast or notification appearing | |
| `impact` | `impact_soft.ogg` | −8 dB | A headline number or a hard section cut, 1–2 per film | Under speech |
| `bell` | `bell.ogg` | −10 dB | End card, only when no logo sting is used | |
| `error` | `error.ogg` | −12 dB | A validation error that the story needs | |

### Generated stings (ElevenLabs sound effects)

| Role | File | Length | Level | Landmark | Use it for |
|---|---|---|---|---|---|
| `logo` | `generated/logo-*.ogg` | 3.5 s | −8 dB | attack | The end card or the brand reveal. Once per film |
| `hero` | `generated/hero-*.ogg` | 0.9 s | −8 dB | the thump | The hero moment (the `hero` scene's payoff frame). Once per film |
| `riser` | `generated/riser-*.ogg` | 1.4 s | −14 dB | **its end** | Into a section change: it ends on the cut |
| `success` | `generated/success-*.ogg` | 1.0 s | −10 dB | attack | Confirmation: "saved", "sent", "all five go out" |
| `whoosh` | `generated/whoosh-*.ogg`, `whoosh_fast-*.ogg` | 0.4 s, 0.15 s | −14/−15 dB | loudest point | A tilt, lift or push-in; a slide transition. Two variants, alternate them |
| `pop` | `generated/pop-*.ogg` | 0.5 s | −14 dB | attack | A tile, chip or icon appearing |

Each entry's prompt is in `manifest.json`. `landmark_s` is the moment inside the file that should line up with the
event (the peak sample; for `riser` it is the end of the file).

## Asking for a sound (contract with `assemble.py`)

- **Automatic:** `click`, `key` and `type` come from `events/<scene>.json` as today. When the manifest has a role,
  the mixer uses the recorded file instead of its built-in synth; when it does not, the synth stays.
- **On a cue:** add `"sting": "<role>"` to any action, for example
  `["all five go out", {"lift": "css:tr.ready"}, {"sting": "hero"}]`. The mixer places the file so its
  `landmark_s` lands on the cue's time.
- **On a scene:** `"sting": "riser"` on a scene puts the riser so it ends on that scene's first frame;
  any other role starts at the scene's first frame.
- **Variants:** several entries with the same role (`key`, `whoosh`) are rotated, never repeated back to back.
- **Mixer duties** (B3): high-pass 200 Hz, low-pass 8 kHz on repeated sounds, pan clicks to the cursor x (±0.3), drop
  the second of two events within 40 ms, no effect in the first 150 ms of a voice phrase.

`manifest.json` entry fields: `name`, `file` (relative to `assets/sfx/`), `role`, `level_db`, `dur`, `peak_db`,
`lufs` (gated, file padded to 3 s), `landmark_s`, `low_share` (energy below 150 Hz), `high_share` (above 6 kHz),
`licence`, `source`, and for generated files `prompt`, `prompt_influence`, `model`.

## Budget per film

Default: clicks only. If the brief wants more, at most two stings in a film (they count toward the review gate's
effects budget), for example one `success` on the hero result and one `logo` on the end card. If you are reaching
for a third, cut one.

## Regenerating or changing the kit

```
python scripts/sounds.py check                 # level, length, loudness of every file; FAIL if a level drifted
python scripts/sounds.py generate              # generate missing stings (asks first; cached by prompt hash)
python scripts/sounds.py relevel               # re-level stings from their kept .src.mp3, no API call
python scripts/sounds.py kit <raw_dir>         # rebuild the recorded kit from the original CC0 files
```

Edit a prompt in `STINGS` in `sounds.py` and `generate` makes only that one (the file name carries the prompt hash).
Keep the generated set at eight or fewer. `ELEVENLABS_API_KEY` is read through `tts.api_key` and never printed.

## Licences

Recorded files: CC0 (Kenney; unicae_games). Generated files: ElevenLabs output from a paid plan. Redistribution
inside a public skill is not verified; see `assets/sfx/LICENSE.md`, which also says how to regenerate them on
your own plan. Do not add files from Sonniss, ZapSplat, Mixkit or Pixabay to the kit: their licences forbid
redistributing them as a library.

## Generated stings are not bundled

The seven ElevenLabs stings (logo, hero, riser, success, whoosh, whoosh_fast, pop) are generated on your own ElevenLabs plan and cached, so the public repo carries only their prompts in `manifest.json`. Run once:

```
python scripts/sounds.py generate --yes     # about 9 s of audio in total; cached by prompt hash
```

Until they exist, `join` falls back to the bundled CC0 kit and the built-in synthesised sounds, so nothing breaks.
