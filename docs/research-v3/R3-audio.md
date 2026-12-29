# R3: Audio that sounds like a production team made it

Date: 2026-12-29. Scope: voice, music, SFX, mix, J/L-cuts, captions for `ui-demo-video`.
All numbers below come from measurements (ffmpeg `ebur128`, `astats`, band-split RMS, `silencedetect`) or from a
numpy pitch tracker. Nobody listened. Anything that needs a listen is labelled **(listen)**.

Spike outputs (durable copy): `C:/Users/Abdullah Naseem/Desktop/Codes/ui-demo-video-notes/research-v3/R3-audio-spike/`
Scratch originals (WAV): `C:/Users/Abdullah Naseem/AppData/Local/Temp/claude/51758eb08f223dfe/c312ceb4-5f81-403c-a589-1d02ca5984a5/scratchpad/r3/`

---

## 1. What is wrong with `Acme-Showcase.mp4` today (measured)

| Measure | Value | Verdict |
|---|---|---|
| Integrated loudness | -16.6 LUFS | OK (target -16 ±1) |
| True peak | **-1.2 dBTP** | Misses our own ≤ -1.5 dBTP spec. `alimiter limit=0.84` is a sample-peak limiter; AAC + inter-sample peaks add ~0.3 dB |
| LRA | 4.2 LU | Fine for narration |
| Stereo | side channel -60.8 dB vs mid -20.4 dB | **Effectively mono.** Bed, SFX and voice are all centred; it sounds "small" |
| Bed spectrum | 1–4 kHz -64 dB, 4–9 kHz -89 dB, lows -42 dB | **A dull sine hum.** Nothing above 1 kHz, crest 10 dB, no pulse. That is the "cheap" feeling, not the mix |
| Silence below -45 dB | none | The bed never lets go, which is fine |

**The seams (the root cause of "the audio cuts the scenes" and "the audio is behind the screen").**
Momentary loudness (400 ms) around each chapter boundary, every 0.2 s from -1.2 s to +1.2 s:

```
seam  7.37:  -17 -24 -32 -32 -30 -26 -24 -22 -22 -22 -15 -12
seam 21.63:  -19 -21 -28 -31 -32 -32 -32 -32 -32 -27 -15 -13
seam 30.47:  -15 -22 -30 -30 -29 -25 -22 -21 -22 -25 -15 -14
seam 48.03:  -24 -30 -30 -29 -28 -25 -22 -21 -23 -15 -14 -15
seam 55.70:  -16 -24 -32 -31 -29 -26 -25 -24 -25 -22 -15 -14
seam 66.00:  -21 -26 -30 -31 -30 -28 -25 -24 -25 -28 -16 -14
```

Every seam has the same shape. The voice stops, then 1.5–2 s of ducked bed sits at -30 to -32 LUFS, about 15 LU below
the voice. The synthetic whoosh then becomes the loudest thing at the cut (-22), and the voice returns **0.8–1.0 s after
the picture has changed**. The repeated, identical hole is the metronome effect, and the late voice is the "audio
behind the picture" complaint. Four measured causes:

1. **TTS trailing silence counts as speech.** ElevenLabs puts every file's tail silence on the final `.`. Measured: the last
   character spans 0.62 s in `open`, `panel` and `before`. Trimming each file with `silenceremove` (end only) removes
   0.24–0.68 s (open 0.53, before 0.61, flow 0.52, after 0.68, link 0.38, panel 0.63, close 0.24). `assemble.runs()`
   treats that `.` as speech, so `plan()` sees less room than there is. `duck_expr` also keeps the bed ducked through
   the seam, which leaves a ducked hole rather than a music swell.
2. **The tails are long.** `tail` is 1.0–1.2 on most scenes, plus that 0.6 s of TTS silence, plus `LEAD` 0.5, minus the
   0.4 s overlap. That leaves about 1.7 s of no voice, which matches the measurement.
3. **No J-cut.** The voice is concatenated per clip and cut mid-overlap, so it can never lead the picture.
4. **The whoosh is the only event at each seam**, and it is pink noise. That makes it the most noticeable sound in the film.

Inside a scene, gaps between sentences run 0.6–0.85 s (`before` 0.67, `panel` 0.85, `close` 0.67). That is longer than
the 250–350 ms our production guide recommends, and it is the model's own sentence pause at stability 0.4.

---

## 2. TTS, state of the art (late 2026)

### Verified live on our key (2026-12-29)

`GET /v1/models` lists: `eleven_v4` (1.0 credit/char, 100k chars/request), `eleven_v4_turbo` (0.5),
`eleven_v3`, `eleven_v3_conversational`, `eleven_multilingual_v2`, flash/turbo v2/v2.5.

A/B on one line (Matilda, "Mark shipped, confirm once, and all five go out, each with an email to the customer."), with
the v3/v4 takes tagged `[confident] ... [pleased]`. About 400 characters were spent in total.

| Take | `/with-timestamps` | Duration | Pitch range p5–p95 (semitones) | Median F0 | Raw LUFS | Notes |
|---|---|---|---|---|---|---|
| v2 (stab 0.4, style 0.15) | yes, 84 chars | 5.20 s | 12.7 | 227 Hz | -21.0 | What we ship |
| v3 (stab 0.5) | yes, **tags come back as characters** | 5.76 s | 14.5 | 225 Hz | -17.7 | `...` gave a 0.82 s pause |
| v4 | yes, tags as characters | 6.00 s | 14.5 | 258 Hz | -19.2 | Shorter pauses (0.26 s). F0 is 30 Hz higher on the same voice ID: possible timbre drift **(listen)** |
| v4 turbo | yes | 5.92 s | 15.6 | 256 Hz | -19.0 | Half price, the widest pitch range |

Files: `R3-audio-spike/v2.mp3`, `v3.mp3`, `v4.mp3`, `v4turbo.mp3`.

Further checks:
- `eleven_v4` **accepts** `previous_text` and `style` without an error (`v4_prev.mp3`).
- `eleven_v4` accepts a `<break time="0.8s"/>` string, but the gap measured 0.49 s, and the tag text comes back in the
  alignment (`v4_break.mp3`). ElevenLabs docs say v3 and v4 do **not** support SSML or break tags.

**Bug to fix in `tts.py`.** `_breaks()` and the v3 check in `_eleven_opts()` look for `"v3"` in the model name. So
`eleven_v4` gets v2 handling: break tags, and stability 0.4 rather than a v3/v4 value. For v3/v4, map `[pause x]` to
punctuation or `[short pause]` tags, and strip `[...]` tags from the alignment before `_unmap` (the tags are in the
returned character list).

The pitch-range proxy is a crude autocorrelation tracker (`R3-audio-spike/scripts/prosody.py`). It ranks takes; it
does not replace a listen.

### Provider comparison

Prices are per 1k characters. Where OpenRouter lists a model, the price is OpenRouter's, read live from
`/api/v1/models?output_modalities=speech` on 2026-12-29.

| Provider / model | Narration naturalness | Prosody control | Timestamps | Price /1k chars | Commercial licence | OpenRouter |
|---|---|---|---|---|---|---|
| **ElevenLabs v4** | Top tier. ElevenLabs reports #1 in the AA Provider-Voice arena; AA standings differ by arena and snapshot | Audio tags (stackable, natural language), CAPS emphasis, stability, similarity, clone strength. No speed or style sliders, no SSML | Character-level (direct API, verified) | $0.08 (OR); 1 credit/char direct | Paid plans: commercial | `elevenlabs/eleven-v4` |
| ElevenLabs v4 turbo | Close to v4 | Same tags | Character-level (verified) | $0.04 | Same | yes |
| ElevenLabs v3 | AA Speech Arena ~1176–1194 Elo | Tags. No break tags, no `previous_text` (HTTP 400 per our earlier check) | Character-level | $0.08 | Same | yes |
| ElevenLabs multilingual v2 (current) | Very good, the steadiest | stability, style, speed, `<break>`, previous/next text | Character-level | $0.08 | Same | yes |
| Google Gemini 3.8 Flash TTS | Top of the OR ranking. Gemini 3.1 Flash TTS ~1204 AA | Natural-language style prompt | No (align) | ~$0.0005 in + $0.009 out per 1k tokens: very cheap | Google terms: commercial OK | yes |
| Cartesia Sonic 3.5/3.6 | AA Controlled-Voice #1 (1105) | Emotion and speed controls | **Word timestamps** (`add_timestamps`) | ~$0.01 per 1k (third-party figure) | Commercial | no |
| Inworld TTS-2 | Strong, cheap | Natural-language pace and tone | Not verified | $0.02 (OR) | Commercial | yes |
| Hume Octave 2 | Very emotive | Acting instructions | — | — | **TTS API retired 2026-11-13** (Hume docs). Drop it | no |
| OpenAI gpt-4o-mini-tts | Good, a bit "assistant" | `instructions` | No (align) | ~$0.015/min | Commercial | yes (`openai/gpt-4o-mini-tts-2025-12-15`) |
| Deepgram Aura-2 | Clear, narrower emotion | None | No (align) | $0.030 | Commercial | Flux TTS only (`deepgram/flux-tts` $0.045) |
| Google Chirp 3 HD | Good | Limited, SSML-ish | Via Cloud API marks | $0.030, 1M free/mo | Commercial | no |
| Azure Neural HD | Good | SSML, styles | Word boundary events | ~$0.022 | Commercial | `microsoft/mai-voice-2.1` $0.022 |
| PlayHT | — | — | — | — | Not re-verified this round | no |

**Lifecycle warning.** The OpenAI `gpt-4o-mini-tts` family (all snapshots, per one aggregator) and `tts-1` are reported to
shut down on **2027-01-06**. `voices.md` already flags plain `gpt-4o-mini-tts`; check whether the 2025-12-15 snapshot
is also affected.

### Recommendation

- **Default: ElevenLabs `eleven_multilingual_v2`.** Keep it for now, but set **stability 0.5** (sentence pauses drift long at 0.4)
  and `style` 0–0.1. It is the only model with a verified `<break>` plus `previous_text`/`next_text` plus character timings.
  It is the safest for sync.
- **Premium: `eleven_v4`**, with one natural-language direction tag per scene (for example
  `[Warm, unhurried product walkthrough]`) and CAPS on a single word per scene, using the 3-take selection below. Ship it
  once tag-stripping from the alignment and the v4 branch in `tts.py` are in. **(listen)** for timbre drift first.
- **Budget or long-form:** `eleven_v4_turbo` (half price) or `google/gemini-3.8-flash-tts` through OpenRouter (needs alignment).

---

## 3. Techniques for natural narration

1. **Three takes, keep the best.** Generate N=3 per scene (3× cost; a 2-minute demo is about 1,800 chars, so about $0.43 on v4).
   Score each take automatically:
   - **WER against the script** from Deepgram nova-3 or faster-whisper, which we already have for alignment. This
     catches mispronunciations and dropped words. Reject any take above 3%.
   - **Pace:** chars per second within ±10% of the scene median (ours measure 13.4–15.6).
   - **Pause sanity:** no gap over 0.9 s unless one is scripted, using `silencedetect -40 dB`.
   - **Liveliness:** pitch range p5–p95 of 10–18 semitones (`prosody.py`). Below 10 sounds flat.
   - **Artifacts:** a sample peak above -0.5 dBFS, or spectral-flatness spikes (clicks or warble), means reject.

   Pick the take with the lowest WER, break ties on pitch range closest to 14. A learned MOS model (UTMOS or
   DNSMOS ONNX) would add onnxruntime plus about 100 MB; skip it unless the simple proxy picks badly.
2. **Per-scene requests with context.** We already send `previous_text` and `next_text` (v2, and verified accepted on v4).
   Also try **request stitching** (`previous_request_ids`) so consecutive scenes keep one intonation arc.
3. **Trim TTS tails at generation**, store the true last-word time, and make punctuation zero-length in `runs()`. This one
   change gives back about 0.5 s per seam.
4. **Room tone.** When there is no music, lay pink noise low-passed at 6 kHz at about -62 dBFS under the whole voice bus.
   Digital-zero gaps between TTS clips read as "assembled". With a music bed this is unnecessary.
5. **Breaths.** v3/v4 tags can ask for `[inhales]`. Use them only at a section start, and **(listen)**. Don't add synthetic breaths.
6. **Voice chain.** The ffmpeg chain is in §8. Measured effect: same loudness, presence 4–9 kHz +2.6 dB, air +2.9 dB,
   low-mid 250 Hz–1 kHz -1.3 dB. TTS dynamics are already tight (LRA 1.1–2.3 LU per scene), so **compression is a
   safety net, not the win**. The EQ, the de-esser and a true-peak-safe limiter are the win.
7. **Key and tempo matching.** For narration, not relevant. What matters is landing section changes on the music's downbeat
   (±150 ms picture nudge).

---

## 4. Music

### Generation APIs

| Service | API | Commercial client work | Notes |
|---|---|---|---|
| **ElevenLabs Music** (`music_v2_5`; v1 deprecated 2027-01-31) | **Yes**, `POST /v1/music`, paid plans | Paid self-serve: commercial online and offline, **except film, TV and studio games** (Enterprise). The tier table in the Music Terms lists extra restrictions for lower tiers, so **check the Starter tier** (our key is Starter) | 3 s–10 min. **Composition plan** with sections and durations, so the length is exact and the ending lands on the outro: back-timing for free. Instrumental option. No BPM parameter: put "96 BPM" in the prompt |
| Stable Audio 2.5 / 3 | Yes (Stability API, fal, Replicate) | Community licence under $1M revenue; Enterprise above | Good for loops and beds |
| Suno | No official public API | Paid plans own outputs; download caps from 2026-09 | Not agent-usable legally via unofficial APIs |
| Udio | No API; downloads disabled since Oct 2025 | — | Out |

### Libraries an agent can use legally

| Library | Agent fetch? | Licence | Verdict |
|---|---|---|---|
| Pixabay Music | **No audio API** (the API covers images and video only); manual download | Free commercial use, no attribution; some tracks still trigger Content ID | The user downloads, the agent uses. Never bundle |
| Free Music Archive | No stable public API | Per track (CC0, CC BY, CC BY-NC) | Only CC0 or CC BY tracks, with credit |
| YouTube Audio Library | No API; terms are per track and aimed at YouTube | Standard licence is YouTube-centric | Avoid for client deliverables |
| Uppbeat, Artlist, Epidemic | No public download API; subscription licence tied to the user's account | Commercial within the subscription | User-supplied file only |
| brag's Sascha Ende tracks | Files in the repo | CC BY 4.0 (needs a credit line) | OK with the credit in the delivery note |

**Recommendation.** By default, generate a bed with ElevenLabs Music from a composition plan sized to the cut, with an
explicit ending section on the outro. Fall back to a user-supplied file. Replace the sine pad, because it is the main
"cheap" signal (§1).

### Tempo and mood per demo type

| Demo | BPM | Palette |
|---|---|---|
| B2B / HR / finance walkthrough | 88–100 | Felt piano, soft Rhodes, light brushed percussion, warm pad |
| Developer tool | 100–115 | Restrained electronic pulse, plucks, sub-light |
| Launch or feature reel | 110–124 | Brighter synth, claps, a riser only into the title |
| Social 9:16 | 115–128 | Punchy, beat from bar 1 |
| Calm explainer | 80–90 | Ambient with a soft pulse (never beatless) |

### Beats and back-timing

- **Generated music:** you set the BPM, so the grid is `t = offset + k * 60/BPM`. Find the offset from the first strong
  onset; no beat tracker is needed.
- **Library tracks:** use numpy only (already a dependency). Take an onset envelope (spectral flux on a 1024/512 STFT),
  autocorrelate it over 60–180 BPM for the tempo, then pick the phase that maximises the envelope at the grid points.
  This is about 40 lines. `aubio` is a lighter alternative to `librosa`; avoid librosa (numba, about 200 MB).
- **Snapping:** move each section seam (not each click) to the nearest downbeat within ±150 ms by nudging
  `transition_ms` or the scene `tail`. Never cut the music.
- **Back-timing:** already in `assemble.py` (`-ss mlen-D`). Add `"end_on": "outro"` so the track's final downbeat lands on
  the outro card's first frame, not on the end of the credits.

---

## 5. SFX: recorded CC0 kit

### Licences

| Source | Licence | Bundle in the skill? |
|---|---|---|
| **Kenney** (Interface Sounds, UI Audio, Impact Sounds, Casino Audio) | CC0 | **Yes**. brag bundles 228 of these |
| OpenGameArt "Keyboard Soundpack #1" (unicae_games) | CC0 | Yes (brag uses it) |
| Freesound, CC0 filter | CC0 per file | Yes for CC0 files. The API search works with a token, but **original downloads need OAuth2**; previews (mp3/ogg) don't. Hand-pick, then commit |
| Sonniss GDC bundles | Royalty-free, single user, commercial OK, no attribution. **No standalone redistribution**; since 2024, **no AI training** | **No.** Use only in renders made on the user's machine |
| ZapSplat | Free tier needs attribution; standard licence forbids redistribution | No |
| Mixkit / Pixabay SFX | Free use, no redistribution as a library | No (fetch at runtime, user's choice) |

### Minimal UI kit (10 sounds, all Kenney CC0 unless noted)

Names follow brag's mapping. Exact files to be auditioned by numbers (brightness and 2–8 kHz energy) before committing.

| Role | File | Level (peak re voice peak) |
|---|---|---|
| Click | Interface Sounds `click_002` (pick the darkest of `click_001..005`) | -12 dB |
| Typing ×4 (round-robin) | unicae_games `keypress-001..004` | -18 dB, ±1.5 dB random |
| Toggle / checkbox | Interface Sounds `switch_002` | -12 dB |
| Select / tick | Interface Sounds `select_008` | -13 dB |
| Pop-in (card or node enters) | Interface Sounds `drop_002` | -14 dB, first and last of a stagger only |
| Soft whoosh (section change) | Recorded air swish. Kenney has none suitable, so use a hand-picked Freesound CC0 whoosh, HP 150 Hz | -14 dB, peak on the transition midpoint |
| Success / confirm | Interface Sounds `confirmation_002` | -10 dB |
| Headline impact (1–2 per film) | Impact Sounds `impactSoft_medium_001` | -8 dB (the loudest effect) |
| Bell (outro alternative) | Impact Sounds `impactBell_heavy_000` | -10 dB, only without a music ending |
| Error (rare) | Interface Sounds `error_005` | -12 dB |

### Layering rules

- Use the timing rules already in `production-craft.md` §5 and brag: align to the start of the animation; pops 0–100 ms
  before the first visible frame.
- Additional rules:
  - HP-filter every effect at 200 Hz (the bed lives below).
  - LP repeated sounds at about 8 kHz.
  - Pan clicks to the cursor's x position (±0.3 max). This also fixes the mono image.
  - Never two effects within 40 ms.
  - Never an effect in the first 150 ms of a voice phrase.

---

## 6. Mix

| Target | Integrated | True peak | Notes |
|---|---|---|---|
| YouTube | -14 LUFS (normalises down only) | -1 dBTP | Delivering -16 is fine: it plays 2 dB quieter, nothing is lost |
| Web player, Slack, Loom-style, client email | **-16 LUFS** | **-1.5 dBTP** (measure true peak, not sample peak) | Our default |
| LinkedIn, Vimeo | No published target; normalisation unconfirmed | -1.5 dBTP | Use -16 (-14 for a punchy social cut) |
| Instagram, TikTok, Shorts | No official target; practice -14 | -1 dBTP | 9:16 export at -14 |
| Spotify (reference) | -14 LUFS | -1 dBTP | Published |

- **Voice intelligibility:** keep the music 18–22 dB under the voice in the speech band. Measure the band, not the overall level.
- **Sidechain vs envelope ducking.** Our `duck_expr` envelope is predictable and look-ahead (it knows the words), which is
  good. Its flaw is that it ducks the *whole* bed. Better: keep the envelope only for a gentle overall duck (-4 dB), and
  carve the speech band with a band-split sidechain (§8). The spike shows the result: under speech, the music's 1–4 kHz
  band is 5.3 dB lower than with today's flat 9 dB duck, while the music in gaps is **4 dB fuller** (-29.1 vs -33.1 LUFS-ish
  RMS). Only the speech band moves, so the bed stops sounding like it pumps.
- **Stereo:** voice centred and mono. Bed full stereo. SFX panned ±0.3. Today's mix is mono (§1).
- **True peak:** oversample before the limiter (`aresample=192000,alimiter...,aresample=48000`), or limit at 0.79
  (-2 dBFS). Then verify `ebur128=peak=true` reads ≤ -1.5 *after* AAC encoding.

---

## 7. J-cuts and L-cuts

**How editors do them in demos.**
- **J-cut** (audio leads): the next scene's first words start 250–400 ms before its picture, so the viewer hears where
  they are going. It is the default at almost every seam in a walkthrough.
- **L-cut** (picture leads, audio trails): the voice finishes its sentence over the *next* picture. Use it when the last
  words describe a result and the next shot is a continuation, or hold the old picture on a result.
- **Section changes:** neither. Leave 700–1,000 ms with the music swelling.
- **Never** J-cut and L-cut the same seam.

**Implementation in `assemble.py`.** Today the voice is the concatenation of per-clip audio cut at the overlap midpoint, so
it is locked to the picture. Instead, build the voice bus as **absolutely placed phrases**. The video graph stays exactly
as it is.

```python
# config: top-level "audio_lead": 0.3 (J), per-scene "audio_lead" override; per-scene "l_cut": 0.4 (seconds of voice
# allowed to run past this clip's picture end). Section seams: "audio_lead": 0.
MIN_GAP, PRE, POST = 0.28, 0.10, 0.18          # min silence between voices; keep the breath / decay

def place_voice(clips, starts, sp, cfg):
    """-> [(clip_index, a0, a1, t_abs)]: trim clip i's audio to [a0,a1] (clip s) and play it at t_abs."""
    out, prev_end = [], -1e9
    for i, c in enumerate(clips):
        runs = sp.get(c.sid)                      # speech runs, punctuation NOT counted (fix runs())
        if not runs:
            continue                               # cards/credits: nothing on the voice bus
        a0, a1 = max(0, runs[0][0] - PRE), runs[-1][1] + POST
        lead = 0.0 if i == 0 else scene_opt(c, cfg, "audio_lead", 0.3)
        t = starts[i] + a0 - lead                  # J-cut: start before the picture
        t = max(t, prev_end + MIN_GAP)             # never overlap two voices; lead shrinks automatically
        out.append((i, a0, a1, t))
        prev_end = t + (a1 - a0)
    return out

# L-cut for scene i: shorten its PICTURE, not its audio:
#   d_i -= l_cut_i (trim the clip's video tail in the [v{i}] chain);  starts[] recomputed by timeline();
#   its placed voice keeps t_abs, so the last words now run over clip i+1's picture.
#   Guard: l_cut_i <= next clip's first-word time - MIN_GAP, and skip audio_lead on seam i+1.

# graph
for k, (i, a0, a1, t) in enumerate(placed):
    g.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim={a0:.3f}:{a1:.3f},asetpts=PTS-STARTPTS,"
             f"afade=in:d=0.015,afade=out:st={a1 - a0 - 0.04:.3f}:d=0.04,adelay={int(t * 1000)}:all=1[vp{k}]")
g.append("".join(f"[vp{k}]" for k in range(len(placed))) +
         f"amix=inputs={len(placed)}:normalize=0,apad=whole_dur={D:.3f},atrim=end={D:.3f}[voice]")

# everything that used clip-relative speech times must shift by delta_i = t - (starts[i] + a0):
#   talk[] for duck_expr, SRT cue times, the boundary report. SFX stay picture-locked (no shift).
# plan(): the transition no longer needs to sit in silence (the voice bus is independent of xfade), so
#   `room` only has to keep the *picture* change away from mid-word of the placed voice (>= 60 ms).
```

Check: the boundary report should print `voice leads picture by X ms` per seam. Then use `ebur128` momentary to confirm
that no seam dips more than 6 LU below the voice for longer than the intended gap.

---

## 8. ffmpeg chains (tested in the spike)

**Voice (per scene, before the linear gain to -16 LUFS):**
```
highpass=f=80:p=2,
equalizer=f=300:t=q:w=1.0:g=-2.5,
equalizer=f=3200:t=q:w=0.9:g=2,
highshelf=f=9000:g=1.5,
deesser=i=0.35:m=0.5:f=0.5:s=o,
acompressor=threshold=-24dB:ratio=2.5:attack=8:release=120:knee=6:makeup=3,
alimiter=limit=0.89:attack=3:release=50:level=disabled
```
**Trim the TTS tail (at generation):** `areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,areverse`

**Music speech-band pocket (voice bus `[vo]` is the key, `[bed]` is already gain-staged):**
```
[bed]equalizer=f=2500:t=o:w=1.5:g=-3,acrossover=split=250 4000:order=4th[lo][mid][hi];
[vo]asplit=2[k1][k2];
[mid][k1]sidechaincompress=threshold=0.015:ratio=6:attack=15:release=380:knee=4[midd];
[lo][k2]sidechaincompress=threshold=0.015:ratio=2:attack=20:release=450:knee=4[lod];
[lod][midd][hi]amix=inputs=3:normalize=0[bedx]
```
(Keep `duck_expr` at about 4 dB on top for the overall level. With look-ahead, delay the key by 0 and the bed by 30 ms
via `adelay` so the attack lands before the first consonant.)

**SFX bus:** `highpass=f=200,lowpass=f=8000,pan=stereo|c0=<L>*c0|c1=<R>*c0` per event.

**Master:** `[mix]aresample=192000,alimiter=limit=0.84:attack=5:release=80:level=disabled,aresample=48000`, then verify
the true peak after AAC.

---

## 9. Captions

| Style | When | Spec |
|---|---|---|
| **Corporate (default)** | Client walkthroughs | Sentence-level, at most 2 lines and 42 chars per line, bottom-centre with an 80 px safe area, a semi-opaque plate, 17–20 chars/s max, a cue at least 1 s long. Optional active-word *colour* (not scale) highlight |
| Social (Reels/TikTok) | 9:16 cut | 1–3 words per cue, large (≈7% of height), centre-lower third, the active word pops (scale 1.08, accent colour), cut on word timings. We have character timings, so this is free |
| Burn-in vs sidecar | — | Always ship the **SRT/VTT sidecar** (accessibility, SEO, LinkedIn and YouTube toggle). Burn in for social (autoplay muted) and for client email |
| Accessibility | — | WCAG 1.2.2 captions; contrast ≥ 4.5:1 on the plate; include speaker labels when there are two voices (`[Customer]`); mark important SFX only if they carry meaning |

---

## 10. Spike results

Script: `R3-audio-spike/scripts/spike.py` (`analyse.py` and `prosody.py` alongside). Inputs: the showcase narration MP3s
(concatenated with 0.45 s gaps) and `media/bed.mp3`. Both voices are normalised to -16 LUFS. "Dense" is a pink-noise
stand-in for real music, used because our bed has nothing in the speech band.

| File | LUFS | Sub <80 | 80–250 | 250–1k | **1–4k** | 4–9k | >9k (band RMS dB) |
|---|---|---|---|---|---|---|---|
| voice_before | -16.0 | -38.0 | -24.3 | -19.8 | -24.1 | -29.7 | -35.3 |
| voice_after (chain) | -16.0 | -38.2 | -25.0 | -21.1 | -23.9 | **-27.1** | **-32.4** |
| bed under voice, before (flat -9 dB) | -31.1 | -43.0 | -35.4 | -37.8 | -57.6 | -84.4 | -95.4 |
| dense under voice, before | -31.0 | -36.4 | -41.4 | -40.6 | -40.7 | -44.0 | -49.3 |
| dense under voice, after (pocket) | -30.5 | -37.7 | -43.0 | -43.1 | -42.7 | -40.8 | -44.1 |

Speech-band (1–4 kHz) margin, voice over music:
- **Dense, whole file:** 16.6 dB before, 18.8 dB after.
- **Dense, during speech only:** music at -40.7 before vs -46.0 after (+5.3 dB of room).
- **Dense, in gaps:** music is fuller after (-29.1 vs -33.1 full band).
- **Real bed:** 33.5 dB margin before and 35.5 dB after. The bed never masked speech; it is simply dull.

Crest factor was not usable as a metric: peak-to-RMS over files with gaps is dominated by the silence. Use per-phrase
LRA instead (1.1–2.3 LU raw).

Listen files (MP3): `voice_before.mp3` / `voice_after.mp3`, `mix_dense_before.mp3` / `mix_dense_after.mp3`,
`mix_bed_before.mp3` / `mix_bed_after.mp3`. Spectrograms: `voice_before.png`, `voice_after.png`,
`mix_dense_before.png`, `mix_dense_after.png`. Numbers: `results.json`.

---

## 11. Top 10 upgrades

| # | Upgrade | Effort | Impact |
|---|---|---|---|
| 1 | **Fix the seams.** Trim TTS tails at generation, make punctuation zero-length in `runs()`, default `tail` 0.35 within a flow and 0.8 at section changes, vary the gaps | S | 5 |
| 2 | **J-cut voice bus** (absolute placement, `audio_lead` 0.3 default, `l_cut` per scene, shifted SRT and ducking) | M | 5 |
| 3 | **Replace the sine pad.** ElevenLabs Music `music_v2_5` from a composition plan sized to the cut, ending on the outro; user-file fallback; licence line in the delivery note | M | 5 |
| 4 | **Bundled CC0 recorded SFX kit** (10 Kenney sounds plus a keyboard pack), HP/LP filtered, stereo-panned to the cursor, levels from §5 | S | 4 |
| 5 | Band-split sidechain pocket plus a lighter (4 dB) envelope duck, so the music swells in gaps instead of a ducked hole | S | 4 |
| 6 | Voice chain (EQ, de-ess, gentle compression) plus a true-peak-safe master (oversampled limiter, verified ≤ -1.5 dBTP after AAC) | S | 3 |
| 7 | Fix the v4 path in `tts.py`: treat v4 like v3 for breaks, strip `[tags]` from the alignment, stability presets. Offer `eleven_v4` as premium with one direction tag per scene | S | 4 |
| 8 | Three-take auto-selection (WER plus pace plus pause plus pitch range), with a report of why a take won | M | 4 |
| 9 | Beat grid (known BPM, or numpy onset autocorrelation) and snapping section seams to downbeats within ±150 ms | M | 3 |
| 10 | Animated word-level captions for the 9:16 cut (active-word pop), corporate style for 16:9, always a VTT sidecar, per-format loudness (-16 main, -14 social) | M | 3 |

Do 1, 2 and 4 first. Together they remove the hole at every seam, the late voice and the synthetic whoosh, which are the
three things the user described.

---

## Sources

- ElevenLabs Eleven v4 docs: https://elevenlabs.io/docs/overview/capabilities/text-to-speech/eleven-v4
- ElevenLabs v4 prompting (tags, no SSML or break, CAPS emphasis): https://elevenlabs.io/docs/best-practices/prompting/eleven-v4
- Audio tags with v3/v4: https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-do-audio-tags-work-with-eleven-v3-and-v4
- v4 launch: https://elevenlabs.io/blog/eleven-v4 · https://techcrunch.com/2026/09/28/elevenlabs-new-v4-speech-model-supports-more-expression-control-and-90-languages/
- ElevenLabs Music: https://elevenlabs.io/docs/overview/capabilities/music.md · terms https://elevenlabs.io/eleven-music-v1-terms · https://elevenlabs.io/docs/help-center/product/core-capabilities/music/what-is-eleven-music
- OpenRouter TTS: https://openrouter.ai/docs/guides/overview/multimodal/tts (prices read live from `/api/v1/models?output_modalities=speech`)
- Artificial Analysis Speech Arena: https://artificialanalysis.ai/text-to-speech/leaderboard · controlled voice https://artificialanalysis.ai/text-to-speech/leaderboard/controlled-voice
- Cartesia timestamps: https://docs.cartesia.ai/2026-03-01/api-reference/tts/sse.md
- Hume TTS retirement: https://dev.hume.ai/docs/text-to-speech-tts/overview
- TTS price aggregates (secondary): https://resources.rework.com/tools/ai-data-infra/best-text-to-speech-apis-2026 · https://awesomeagents.ai/pricing/voice-tts-pricing/
- Stable Audio licensing: https://stability.ai/explainers/stable-audio-vs-competitors-licensing-export-rights-and-self-hosting-compared
- Pixabay licence and API (no audio endpoint): https://pixabay.com/service/faq/ · https://pixabay.com/api/docs/
- YouTube Audio Library: https://support.google.com/youtube/answer/3376882
- Freesound API (OAuth2 for originals): https://freesound.org/docs/api/overview.html · https://freesound.org/docs/api/authentication.html
- Sonniss GDC licence summary: https://licenseorg.com/guide/music-audio/sonniss · https://gamefromscratch.com/?p=28664
- brag audio rules and Kenney mapping: https://github.com/latent-spaces/brag/blob/main/skills/brag/references/audio.md
- Loudness: https://support.spotify.com/ao-en/artists/article/loudness-normalization/ · https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026
