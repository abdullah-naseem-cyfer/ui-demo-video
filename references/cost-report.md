# Cost report

```
demo.py start  storyboard.json    # before planning; the file need not exist yet
demo.py report storyboard.json    # after the last review: summary in the terminal, page in .demo-work/<name>/cost-report.html
```

**What is logged.** Every `demo.py` command and `review.py` run adds its time, and every paid request that succeeds adds its characters, to
`~/.ui-demo-video/spend.jsonl`. No script text, keys or client data go in, only the storyboard's path and scene ids. `UI_DEMO_LEDGER` moves the file.

| Number | Where it comes from |
|---|---|
| Characters | The text spoken, after pronunciations are applied. `<break>` pauses are left out, though ElevenLabs charges a little for them |
| Retakes | A scene voiced again in a later run |
| Audio dollars | Characters × the public rate in `assets/prices.json`. ElevenLabs also reports the credits it billed, which is the exact figure: give your plan's price per 1,000 credits (below) and those are used instead. OpenRouter requests use the real charge when OpenRouter returns one (not yet tried with a live key) |
| Claude tokens | Claude Code's own session logs on this computer: the main session, and each helper agent by name |
| Claude dollars | Those tokens at API list prices. On a subscription nobody was billed this |
| Working / waiting | Working is any time Claude, a helper, a command or a background job was busy. Waiting is the rest, after Claude finished and before the next message |

**Your own rates.** Put them in `~/.ui-demo-video/prices.json`, which survives updates of the skill. Only name what differs:

```json
{"elevenlabs_per_1k_credits": 0.22, "voice_per_1k_chars": {"openai/gpt-4o-mini-tts-2025-12-15": 0.015}}
```

The numbers above are made up. A credit price is your monthly fee ÷ the credits it includes × 1,000. Voice keys are `provider/model`. Something without a price is shown as "no price", and the total then says "at least".

**Limits**
- Everything in the session between `start` and the last command counts, including unrelated questions asked in between.
- Two films made at once in one session share their time and tokens; the report says so and names the other film.
- Time spent on a permission prompt counts as working.
- Work done outside Claude Code has times and audio, but no tokens.
- List prices change. Check the `sources` in `assets/prices.json` and update `checked` when they do.
