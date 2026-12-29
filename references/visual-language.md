# Visual language: one grammar for motion, emphasis, type and colour

A video looks premium when every choice repeats. The same transition means the same thing each time, one thing is emphasised at a time, and colour carries meaning. This file sets the defaults and says when to leave them. The mechanics live elsewhere: transitions and exports in `assembly.md`, themes and card layouts in `themes.md`, diagrams in `diagrams.md`, zoom, frames and spotlight in `camera.md`, actions in `storyboard.md`.

## Contents
- The five rules
- Transitions
- Emphasis hierarchy
- Camera and zoom
- Cursor
- Timing against the voice
- Motion values
- Cards and type
- Colour
- Choosing a theme
- Consistency across the video
- Accessibility
- Signs it looks AI-generic

## The five rules

1. **One emphasis at a time.** At any moment the frame has a single thing asking for attention.
2. **Motion explains.** Something moves because the viewer needs to follow it. Nothing moves for decoration.
3. **The picture leads the word** by about 150 ms.
4. **Accent colour means "look here" or "this is the new one".** It is never used for decoration.
5. **Decide once, repeat.** One transition for scene changes, one zoom scale per kind of target, one card style per job.

## Transitions

Each transition tells the viewer what kind of change just happened. Use the table as written; mixing styles is the fastest way to look amateur.

| Change | Transition | Duration | Why |
|---|---|---|---|
| Next scene, same app and topic | Cut, or 200–300 ms fade | 0–300 ms | Continuity. The default for most joins. |
| New section or topic | Dip to the theme background | 400–600 ms | A breath. Marks a chapter. |
| Into or out of a card | Fade | 300–400 ms | Cards are a different layer, so they dissolve. |
| Before → after | Wipe or slide, always left to right | 500–700 ms | Direction reads as progress. Same direction every time. |
| Step N → step N+1 in a tutorial | Slide in the reading direction | 400–500 ms | Sequence. |
| Overview → detail in the same screen | Camera zoom, with no transition | 600–900 ms | It's the same place. |
| Opening and closing of the whole video | Fade from and to the background | 500–800 ms | |

- **Budget:** at most two transition styles besides the cut in one video. A third needs a reason.
- **Zoom transitions between scenes:** only when the next scene is literally inside the thing you zoomed toward. Otherwise skip them.
- **Never** spin, flip, bounce, glitch or use a 3D cube.
- **Cut on action.** Leave a scene just after a result lands, and start the next with the screen already settled. Hold 0.6–0.9 s after the last word so the cut doesn't clip a thought.

## Emphasis hierarchy

Pick the lightest tool that works. One active at a time; clear it before the next.

| Level | Tool | Use for | Limit |
|---|---|---|---|
| 1 | Cursor resting on the thing | Most moments | Always available |
| 2 | Zoom | A target smaller than a fifth of the frame | One zoom held at a time |
| 3 | Highlight (outline or tint on an element) | Pointing at one of several similar things | One element, 1.5–4 s |
| 4 | Spotlight (dim everything else) | The single most important moment of a scene | Once per scene, at most 3 per video |
| 5 | Callout (label with a pointer) | Something that needs a name the UI doesn't show | 5 words or fewer, one at a time |
| 6 | Tag (corner number) | The number the scene proves | One per scene, appears when the voice says it |
| 7 | Card | An idea that isn't on any screen | See cards below |

Persistent labels are separate from emphasis: the **chip** ("Today", "Proposal", "Step 2 of 4") states what is on screen and stays for the whole scene. It should be quiet: small, muted, top left.

- Zoom plus a highlight on the zoomed target is acceptable. Spotlight plus callout plus tag is three things shouting.
- Blur is for privacy. It is never used for emphasis.
- If a scene needs more than three emphasis moments, it's two scenes.

## Camera and zoom

| Target | Scale | Hold |
|---|---|---|
| Whole screen, establishing | 1.0 | 2 s or more before the first zoom |
| A panel, table section or dialog | 1.3–1.5 | As long as it's discussed |
| A toolbar, row or form group | 1.5–1.8 | 2 s or more |
| One control or one number | 1.8–2.2 | 1.5–3 s |

- **Start wide.** Show the full screen at the start of each scene so the viewer knows where they are.
- **Zoom in 700–900 ms, out 600–800 ms.** Faster feels jerky, slower drags.
- **Maximum 3 zooms per scene**, and at least 2 s between zoom changes. A camera that never rests is tiring.
- **Pan between two zoomed targets** only if they're near each other. Otherwise unzoom, then zoom.
- **Don't zoom on every click.** Zoom when the detail is small or the result matters. A tight frame hides context.
- **Keep the target in the upper two thirds** so captions never cover it.
- **Never past 2.2**, or past the point where text goes soft.
- **Device frames:** one frame for the whole video (browser for web apps, phone for mobile views). Switch frame only when the device itself is the point.

## Cursor

| Move | Duration |
|---|---|
| Short (under a quarter of the screen) | 350–500 ms |
| Medium | 500–650 ms |
| Across the screen | 700–850 ms |
| Tutorials: add 20–30% to all of these | |

- Ease in and out. The cursor accelerates, travels, settles.
- **Arrive, wait 150–250 ms, click.** The pause lets the eye catch up.
- **After a click, hold 400–600 ms** before the next move so the result is seen.
- Park the cursor beside what's being discussed, never on top of the text being read.
- Hide the cursor on cards, diagrams and stills.
- No circling or wiggling to point. Use a highlight.
- More than 4 cursor actions in 10 seconds reads as frantic. Cut an action or split the scene.

## Timing against the voice

| Event | When |
|---|---|
| A reveal, highlight or tag | Starts 100–200 ms before the word that names it |
| Cursor move to a control | Starts early enough to arrive as the control is named (about one move-duration ahead) |
| Click | On the verb ("select", "press") or just after it |
| Zoom in | Begins on the clause that introduces the target, finished before its key word |
| Zoom out | On the sentence break |
| Card item or stat | As the voice starts saying that item |
| Count-up on a stat | Finishes as the number is spoken; 600–900 ms long |
| Scene change | 0.6–0.9 s after the last word |

A cue fires when the voice starts its phrase. To lead the word, cue on the word or two before the key word, since `after` can only delay. Late visuals feel broken; visuals that are 150 ms early feel in sync. Anything more than 400 ms early looks like a spoiler.

Silence is allowed for up to about 1.5 s while a result appears. Longer than 2 s with nothing moving and nothing said is dead air.

## Motion values

| Kind | Duration | Easing |
|---|---|---|
| Small UI change (highlight, chip, tag) | 150–250 ms | Ease out |
| Element entering (callout, card item, lower third) | 250–400 ms | Ease out |
| Element leaving | 150–250 ms | Ease in. Exits are quicker than entrances. |
| Camera, cursor, large moves | 500–900 ms | Ease in and out |
| Stagger between list items | 60–100 ms | |
| Travel distance for entering elements | 12–24 px | Fade plus a small rise. Never fly in from off screen. |

- No linear easing on anything a viewer watches move. No bounce or overshoot on text.
- **Staging:** when one thing moves, everything else is still.
- **Anticipation:** the cursor approach is the anticipation for a click. A 150–250 ms pause before the click is enough.
- **Follow-through:** let a result sit for at least 500 ms before anything else changes.
- Diagrams draw in the order the voice explains them, one element per phrase.

## Cards and type

Layouts are in `themes.md`. Rules that hold for all of them:

| Element | Size at 1080p | Limit |
|---|---|---|
| Title | 64–88 px, weight 600–700 | 7 words, 2 lines |
| Subtitle | 32–40 px | 12 words |
| Stat number | 120–180 px | 3 stats per card, 4 at most |
| Stat label | 28–32 px | 4 words |
| List item | 36–44 px | 5 items, 6 words each |
| Quote | 44–56 px | 25 words |
| Smallest text anywhere | 28 px | Nothing below this |

- **One job per card.** A title card names; a stat card proves; a checklist card lists. A card doing two jobs becomes two cards.
- **Reading time:** on screen for at least 3 s, or 0.4 s per word plus 1 s, whichever is longer.
- **The voice and the card say the same thing in different lengths.** The card is the headline, the voice is the sentence. Never put the full narration on a card.
- **Two typefaces at most**, one preferred. Two weights. Numbers in tabular figures so count-ups don't jitter.
- **Left-align lists and anything over two lines.** Centre only short titles and single stats.
- **Margins:** keep all text inside the central 90% of the frame; 96 px or more from each edge at 1080p.
- Cards are 10–25% of the running time. More than that and it's a slideshow; show the product.
- For vertical or square exports, re-check every card: titles shrink to 5 words, lists to 4 items.

## Colour

| Role | Use | Share of the frame |
|---|---|---|
| Background | Stage behind the app, card backgrounds | Most of it |
| Ink | Text | |
| Muted | Secondary text, the "before" state, chips | |
| Accent | The one thing to look at; the "after" state; the key number | Under 10% |
| Alert | Problems and errors only | Rare |

- **Before is muted, after is accent.** Grey or desaturated chip and bars for the old version, accent for the new. Hold this in chips, compare cards, diagrams and tags alike.
- **Don't paint the old version red.** Red says "wrong". Muted says "earlier". The second is fairer and more credible.
- **One accent.** If the product's own UI is strongly coloured, choose an accent that doesn't fight it, or use the product's brand colour.
- **Never rely on colour alone.** Before and after also differ by label and position (before on the left, after on the right).
- **The stage background stays calm:** a dark or soft neutral gradient with low contrast. No busy patterns or stock imagery behind the app.
- Highlights and spotlights use the accent; callout text is ink on a solid surface.

## Choosing a theme

Pick from the presets in `themes.md` by audience first, brand second.

| Situation | Choose |
|---|---|
| The client has brand colours | A neutral preset with their primary colour as accent |
| Enterprise, finance, legal, healthcare | Dark navy or light neutral, restrained accent, no gradients on text |
| Startup, design-led product | A light or high-contrast preset with one saturated accent |
| The app itself is dark | A lighter or contrasting stage so the app window reads as an object |
| The app itself is light | A dark stage |
| Internal update | The plainest preset. Spend the effort on content. |
| Tutorial | A light, quiet preset with large type |

Don't put the client's logo on every frame. Once on the title card, once at the close. Never recolour or restyle the client's UI to match the theme.

## Consistency across the video

Decide these once in the plan and never vary them:

- One theme, one accent, one typeface.
- One chip vocabulary ("Today" / "Proposal", or "Before" / "After"), same position, same colours.
- The same card layout for the same job every time.
- The same transition for the same kind of change.
- The same zoom scale for the same kind of target.
- The same device frame and the same app viewport size.
- Before on the left or first, after on the right or second. Always.
- Tag in the same corner; lower thirds in the same place.
- Music, if any, at one level under the voice (see `assembly.md`), and the same track throughout.

## Accessibility

- **Captions on by default**, plus the SRT. They must match the spoken words, with digits and brand names fixed through `display`.
- **Caption shape:** one line where possible, two at most, about 40 characters a line when stacked. On screen at least 1 s, and at a reading rate no faster than 180 wpm, which the narration pace already guarantees.
- **Contrast:** 4.5:1 or better for text under 36 px, 3:1 for larger text. Captions sit on a solid or strongly dimmed backing.
- **Nothing important under the captions.** Keep targets in the upper two thirds.
- **No flashing** more than three times a second. No rapid full-frame strobing transitions.
- **Colour is never the only signal.** Pair it with a label, an icon or a position.
- **Motion:** avoid large, fast full-frame moves back to back. Give the camera rests.
- **The video works with the sound off** (captions, tags and cards carry the argument) and with the picture ignored (the narration names what changed and by how much).

## Signs it looks AI-generic

Fix any of these before delivery:

- Purple-to-blue gradient background with glowing text.
- A logo animation or a "welcome" card before the point.
- Every scene joined by a different transition.
- Zooming on every click.
- Emoji or sparkle icons on cards.
- Three stats that all read "10x", "100%" or "seamless".
- Centred paragraphs of text on a card.
- Callouts, a spotlight and a tag on screen together.
- Card text that repeats the narration word for word.
- The old version shown in red with a cross through it.
