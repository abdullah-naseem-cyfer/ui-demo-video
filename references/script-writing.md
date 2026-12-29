# Writing the narration

The script decides whether the video persuades or gets skipped. These rules come from real client demos and the feedback on them.

## The voice

- **Talk like a person showing a colleague something.** Short sentences. Plain words. Contractions ("here's", "you don't").
- **Concrete over abstract.** Name the button, count the clicks, give the number. "Six steps become two" lands; "a streamlined, intuitive workflow" is noise.
- **UI and UX, not plumbing.** Talk about what the user sees, does and saves. Leave out APIs, databases, models and "under the hood", unless the audience is technical and asked for it.
- **One idea per sentence, one change per scene.** If a scene needs "and also", split it.
- **Let the screen do half the work.** Don't describe what's obviously visible ("here you can see a table with rows"). Say why it matters while the cursor shows it.
- **Fair to the "before".** When comparing with today's app or another proposal, say what was good about it before saying what changed. Clients trust a balanced comparison more than a teardown.
- **Credit honestly, once.** If AI agents or a particular team did the work, say so where it explains the result ("the agents counted every click in today's flow"). Don't repeat it in every scene.

## Phrases that make it sound machine-written

Cut these on sight; rewrite the sentence plainly:

- "It's not X, it's Y" / "not just X, but Y" / "less X, more Y" reveals
- "Imagine…", "What if I told you…", "Let's dive in", "Here's the thing"
- "seamless", "intuitive", "effortless", "powerful", "robust", "elevate", "unlock", "supercharge", "game-changer", "at your fingertips", "streamlined experience"
- Triplets for rhythm ("faster, smarter, simpler")
- Rhetorical questions answered in the next sentence ("Why does this matter? Because…")
- Stacked em-dashes and colon reveals ("The result: …")

## Structure that works

| Part | Length | Job |
|---|---|---|
| Cold open | 10–15 s | The problem today, shown or counted. No logo, no "welcome". |
| Context | 1–2 sentences | What was done, by whom, how it was checked. |
| Feature scenes | 15–45 s each, 3–6 of them | One change each: what it was, what it is now, the evidence. |
| Close | 10–15 s | The overall result in numbers, and what you want from the viewer next. |

A feature scene usually runs: **the situation** (one line) → **the action on screen** (cursor and clicks, narrated briefly) → **the evidence** (a number, a before/after) → **out**.

## Writing for the voice

- Spell numbers the way they should be said when the voice might stumble: "three hundred and nine", "twenty to fifty". Then add a `display` entry so captions show "309" and "20 to 50".
- Spell brand names phonetically if needed ("Key Hires"), and fix them in `display` ("Key Hires" → "KeyHires").
- An ellipsis with spaces (" … ") makes a natural pause. Use it sparingly, before a key number.
- Keep each scene's text under ~600 characters; long scenes are hard to cue and tiring to watch.
- Read it aloud. If you run out of breath, the sentence is too long.

## Multi-voice scenes

A second voice works best as a short, real question or reaction ("Where did all the buttons go?"), followed by the narrator's answer on screen. Keep the second voice to one line per scene, and don't use it in every scene. For a two-presenter video, alternate whole scenes rather than individual sentences.

## Before you generate voice

Show the full script to the user as plain text, scene by scene, with its title. Ask for changes now; regenerating voice costs credits, editing text doesn't.
