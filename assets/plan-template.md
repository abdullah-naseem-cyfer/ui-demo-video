# Demo video plan: <working title>

Fill this in before writing any storyboard JSON, and show it to the user for approval. Keep it to one or two screens. Guidance: `references/storytelling.md` (frameworks, evidence), `references/script-writing.md` (words), `references/visual-language.md` (look and motion).

## 1. Brief

| Item | Answer |
|---|---|
| Audience (role, how technical, what they already know) | |
| Goal: after watching they believe… (one claim, with a number) | |
| The ask (one action, who, by when) | |
| Type | redesign proposal / feature launch / tutorial / sales demo / stakeholder update |
| Target length | e.g. 2:00 (about 275 words) |
| Where it will be watched | email link / call / social; 16:9, square or vertical |
| Target app (URL or file, login needed?) | |
| "Before" material (old app, screenshots, recording, other proposal) | |
| Narrator voice and accent; second voice? | |
| Language(s) | |
| Perspective ("we", "the team"); credit AI agents? where? | |
| Theme preset, accent colour, client logo | |
| Music | none / track name |
| Deadline | |

**One-sentence test:** After watching, ______ will believe ______ and will ______.

## 2. Evidence

Count both sides the same way. No row without a source. Mark the headline number.

| # | Metric | Before | After | How it was counted / source | Used in scene | Headline? |
|---|---|---|---|---|---|---|
| E1 | | | | | | |
| E2 | | | | | | |
| E3 | | | | | | |

What the old version (or the other proposal) did well, in one sentence:

Things that now appear only when needed (tidying worth showing):

## 3. Visual decisions (set once, used everywhere)

| Decision | Choice |
|---|---|
| Chip labels | e.g. "Today" (muted) / "Proposal" (accent) |
| Default scene transition | cut / short fade |
| Section transition | dip to background |
| Before → after transition | wipe left to right |
| Device frame and viewport | |
| Zoom scales | panel 1.4, row or toolbar 1.6, control 2.0 |
| Card layouts used | title, compare, stat grid, checklist… |
| Diagrams needed | |

## 4. Scenes

4–8 scenes. One change per scene. One emphasis at a time.

| id | Beat | Secs | On screen (source, start state, actions) | Proof (E#) | Voice line draft | Emphasis and effects | Transition in |
|---|---|---|---|---|---|---|---|
| open | Cold open | 12 | | | | | fade from bg |
| | | | | | | | |
| | | | | | | | |
| | | | | | | | |
| close | Result and ask | 12 | | | | | |

Totals: ___ seconds, ___ words (seconds × 2.3 is the budget).

Left out on purpose, and why:

## 5. Risks and gaps

| Risk | Check | Plan |
|---|---|---|
| Real customer or personal data on screen | | sample data / blur / hide selector |
| Internal banners, dev toolbars, "needs backend" notes | | `target.hide` |
| Screens or states that don't exist yet | | card or diagram in their place / cut the scene |
| Login, slow loads, flaky or animated elements | | `storage_state`, `ready`, waits |
| A number that can't be verified | | re-count or drop it |
| Names hard to pronounce (brands, people) | | pronunciation entry, `display` fix |
| Client brand use (logo, colours) allowed? | | |
| Claims about the old version or a competitor are fair and factual | | |
| Estimated voice cost (characters) | | tell the user before `voice` |

## 6. Approval checklist

Before writing JSON:

- [ ] The one-sentence test is filled in and the user agrees with it.
- [ ] The ask is a single action with who and when.
- [ ] Every number in the scene table points to an evidence row with a source.
- [ ] The old version gets one fair sentence.
- [ ] The first scene makes the point inside 10 seconds, with no greeting or logo.
- [ ] Each scene has one change and at most one number (or one before/after pair).
- [ ] Word count fits the length budget.
- [ ] The visual decisions table is complete and nothing in the scene table contradicts it.
- [ ] Data privacy is handled for every screen shown.
- [ ] The user has approved this plan.

Before generating voice:

- [ ] The full script scores 2 on every line of the rubric in `script-writing.md`.
- [ ] No hits from the banned-phrase list.
- [ ] The user has read and approved the script text.
- [ ] `check` reports 0 problems and the character count has been reported.
