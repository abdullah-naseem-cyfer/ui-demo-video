# Sound kit licences and attribution

## Recorded effects (CC0 1.0, public domain)

No attribution is required. We credit the authors anyway.

| Files | Author and pack | Source | Licence |
|---|---|---|---|
| `click.ogg` (click_002), `click_soft.ogg` (click_001), `toggle.ogg` (switch_002), `drop.ogg` (drop_002), `notify.ogg` (bong_001), `error.ogg` (error_005) | Kenney, *Interface Sounds* | https://kenney.nl/assets/interface-sounds | CC0 1.0 |
| `tick.ogg` (click1) | Kenney, *UI Audio* | https://kenney.nl/assets/ui-audio | CC0 1.0 |
| `impact_soft.ogg` (impactSoft_medium_001), `bell.ogg` (impactBell_heavy_000) | Kenney, *Impact Sounds* | https://kenney.nl/assets/impact-sounds | CC0 1.0 |
| `key_1..4.ogg` (keypress-001..004), `type_burst.ogg` (1.6 s of human_vel-001) | unicae_games / inconsequentialist, *Keyboard Soundpack #1* | https://opengameart.org/content/keyboard-soundpack-1-typing-and-single-keystrokes | CC0 1.0 |

- The Kenney files were taken unmodified from the copy bundled in latent-spaces/brag
  (`skills/brag/assets/sfx/`, https://github.com/latent-spaces/brag). That repository is MIT; the sounds in it are
  Kenney's CC0 originals. Kenney's site serves the packs only through a browser download.
- The keyboard files come from the pack's own zip on OpenGameArt, whose readme says "Free to use however you like."
- Every file was trimmed, peak-levelled and re-encoded (48 kHz mono Ogg Vorbis) by `scripts/sounds.py kit`.
  CC0 places no conditions on modified copies.
- CC0 legal code: https://creativecommons.org/publicdomain/zero/1.0/legalcode

## Generated stings (`generated/`)

`logo`, `hero`, `riser`, `success`, `whoosh`, `whoosh_fast` and `pop` were generated with the ElevenLabs
sound-effects API (`eleven_text_to_sound_v2`) on the maintainer's paid plan. Their prompts are in `manifest.json`.
ElevenLabs grants commercial use of output generated on a paid plan; free-plan output needs attribution and is
non-commercial. **Not verified:** whether redistributing these files inside a public skill is covered by those
terms. If that matters for your project, delete `generated/` and run `python scripts/sounds.py generate` on your
own plan (the same prompts, about 9 s of audio), or leave them out: the mixer falls back to the recorded kit and
its built-in synth.

New generations keep the unprocessed API output beside each file as `.src.mp3`, so `sounds.py relevel` can
re-level without paying again. The seven files shipped here predate that and have no `.src.mp3`.
