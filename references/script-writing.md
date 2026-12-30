# Writing the narration

The script decides whether the video persuades or gets skipped. These rules come from real client demos and the feedback on them. For the shape of the whole video (frameworks, hooks, the ask) read `storytelling.md` first; this file is about the words.

## Contents
- The voice
- Numbers and pace
- Sentences and verbs
- Using numbers
- Phrases that make it sound machine-written
- Rewrites: slop to human
- Structure that works
- Writing for the voice
- Multi-voice scenes
- Review rubric
- Before you generate voice

## The voice

- **Talk like a person showing a colleague something.** Short sentences. Plain words. Contractions ("here's", "you don't").
- **Concrete over abstract.** Name the button, count the clicks, give the number. "Six steps become two" lands; "a streamlined, intuitive workflow" is noise.
- **UI and UX, not plumbing.** Talk about what the user sees, does and saves. Leave out APIs, databases, models and "under the hood", unless the audience is technical and asked for it.
- **One idea per sentence, one change per scene.** If a scene needs "and also", split it.
- **Let the screen do half the work.** Don't describe what's obviously visible ("here you can see a table with rows"). Say why it matters while the cursor shows it.
- **Fair to the "before".** When comparing with today's app or another proposal, say what was good about it before saying what changed. Clients trust a balanced comparison more than a teardown.
- **Credit honestly, once.** If AI agents or a particular team did the work, say so where it explains the result ("the agents counted every click in today's flow"). Don't repeat it in every scene.
- **Tidying is a feature. Say so.** When something now appears only when it's needed (a bulk bar on selection, a menu that replaced six buttons), name what the screen looks like at rest and what brings the control back.
- **Professional, never stiff.** The viewer is a client. No slang, no jokes at the old version's expense, no hype. Also no "we are pleased to present".
- **Say "you" more than "we".** The viewer's task is the subject. "You select two rows" beats "we've implemented multi-select".

## Numbers and pace

| Thing | Target | Limit |
|---|---|---|
| Speaking pace | 140–155 wpm for demos | 130–140 for tutorials; never over 165 |
| Words per second of video | about 2.3 | Budget: seconds × 2.3 = words |
| 60 s / 90 s / 120 s / 180 s | 135 / 205 / 275 / 415 words | Leaves room for pauses and action |
| Sentence length | 8–14 words on average | 20 maximum |
| Scene text | 40–100 words, 15–40 s | 600 characters maximum |
| First sentence of the video | 12 words or fewer | Contains the problem or the number |
| Sentences per scene | 3–6 | |
| Numbers per scene | 1 | 2 if they are a before and after pair |
| Numbers per video | 3 that matter | The headline number is said at the open and the close |

Leave about 15% of each scene unspoken. Clicks, reveals and results need air, and the voice speed setting (`voices.md`) shifts the real pace. After `voice`, check the real duration of each scene and trim text where a scene runs long.

### Give each step room

People are watching, not racing. Every action the voice names needs time for the eye to find it, see it happen and see the result, roughly a second and a half before the next one. Write for that:

- **One action per clause, with a breath between.** "You click Edit, [pause 0.5] set the status to Shipped, [pause 0.5] and save." not "Edit. Shipped. Save." Rapid-fire fragments make every cue fire 0.4 s apart and the picture looks like a machine running a script.
- **Say the result, not only the action.** "and the panel opens beside the list" gives the panel time on screen; "Click the row." cuts away the moment it opens.
- **Pause after the point lands.** A `[pause 0.6]` after the line that delivers the result lets the viewer take it in before the next scene.
- **Fewer steps, shown properly, beat every step rushed.** If a flow has eight clicks, narrate the three that matter and let the rest happen silently with time.

The joiner helps: the default `"pace": "calm"` keeps sentence pauses near 0.55 s, holds each scene 1.2 s after its last click and 0.7 s after its last word, and leaves 0.6 s between scenes. Annotations stay up at least 1.2 s (`min_dwell_ms`). Use `"pace": "brisk"` only for a short social cut.

## Sentences and verbs

- **Subject, verb, object.** "Select two rows. The bar appears."
- **Present tense, active voice.** "The bar appears", in place of "the bar will be displayed".
- **Use the verb the user would use.** Click, select, type, drag, pick, open, send, undo. Avoid "leverage", "utilise", "enable", "facilitate", "navigate to", "interact with".
- **Name controls exactly as labelled on screen**, in the same case. If the button says "Add candidates", say "Add candidates".
- **Front-load the point.** "Four clicks. That's the whole flow now." beats a sentence that ends on the number after three clauses.
- **Vary length.** Two short sentences, then a longer one. Three short ones in a row sound like a telegram.
- **Cut openers:** "So", "Now", "Next up", "As you can see", "Basically", "Essentially", "Simply".
- **Cut hedges and intensifiers:** "really", "very", "just", "quite", "actually", "incredibly".
- **No setup lines.** "Let me show you how it works" says nothing. Show it.
- **One breath per sentence.** Read it aloud. If you run out of air, split it.

## Using numbers

- **Before and after together, same unit:** "Fourteen clicks, now four." Never "71% fewer clicks" on its own; say the counts and let the viewer do the sum.
- **Small whole numbers beat percentages.** Use a percentage only when the base is large and known.
- **Multiply by frequency when the saving is small:** "Four clicks saved, forty times a day."
- **Round honestly.** "About four minutes" is fine; "under five seconds" needs a stopwatch behind it.
- **Every number has a source** in the plan's evidence table. If it isn't there, it doesn't go in the script.
- **Say the number as the screen shows it.** The tag, the card and the voice all carry the same figure at the same moment.
- **No invented statistics, ever.** If you didn't count it, describe what's visible.

## Phrases that make it sound machine-written

Cut these on sight; rewrite the sentence plainly.

| Kind | Examples |
|---|---|
| Contrast reveals | "It's not X, it's Y", "not just X, but Y", "less X, more Y", "X, without the Y", "more than just a…" |
| Openers | "Imagine…", "What if I told you…", "Let's dive in", "Here's the thing", "Picture this", "In today's fast-paced world", "Meet…", "Say hello to…", "Welcome to…" |
| Hype adjectives | seamless, intuitive, effortless, powerful, robust, sleek, stunning, cutting-edge, next-level, revolutionary, modern, clean (as praise), delightful, frictionless |
| Hype verbs | elevate, unlock, supercharge, empower, transform, reimagine, revolutionise, streamline, leverage, harness, unleash, take it to the next level |
| Empty nouns | game-changer, solution, experience (as in "user experience journey"), ecosystem, workflow magic, single source of truth, at your fingertips, with ease, in no time |
| Rhythm tricks | Triplets ("faster, smarter, simpler"); rhetorical questions answered in the next sentence ("Why does this matter? Because…"); one-word sentences for drama ("Simple." "Done." used more than once); stacked dashes and colon reveals ("The result: …") |
| Narrating the video | "In this video", "as you can see", "let's take a look", "let me walk you through", "moving on", "last but not least", "and that's it!" |
| Sign-offs | "Thanks for watching", "we can't wait to…", "we're excited to…", "stay tuned" |
| Signposting | "It's worth noting", "importantly", "the key takeaway is", "at the end of the day", "in short" |
| Backend talk for a UI audience | "the API returns", "under the hood", "we refactored", "the model", "the database", "the component", "state" |
| Unfair to the old version | "clunky", "messy", "outdated", "confusing", "a nightmare", "broken" |

Adjectives are the usual culprit. If a sentence still makes its point with the adjective removed, remove it. If it doesn't, replace the adjective with the number or the visible fact.

## Rewrites: slop to human

| Machine-written | Human |
|---|---|
| "Imagine a pipeline that works the way you do." | "This is the pipeline. Nine columns, where there were fourteen." |
| "It's not just a redesign, it's a whole new way to manage candidates." | "The page does the same job. It takes fewer clicks to do it." |
| "Our powerful new bulk bar puts everything at your fingertips." | "Select a row and the bulk bar appears. Clear it and the bar goes." |
| "We've streamlined the messaging workflow for a seamless experience." | "Messaging a shortlist took fourteen clicks. It takes four." |
| "The old interface was cluttered and confusing." | "The old page showed every action at once. Nothing was hidden, which also meant thirty-five things to scan." |
| "Why does this matter? Because every second counts." | "A recruiter does this forty times a day." |
| "Faster, smarter, simpler." | "Two steps, down from six." |
| "As you can see, there is a table with a list of candidates." | "Last contact now sits under the next step." |
| "Under the hood, the API batches the requests to improve performance." | "Send goes to all nineteen at once." |
| "Our AI agents worked tirelessly to revolutionise every screen." | "Agents walked all thirty-five actions and counted the clicks. That's where these numbers come from." |
| "Let me walk you through the export feature." | "Export has three kinds. Pick one and it tells you when the file's ready." |
| "This intuitive dialog makes it effortless to avoid mistakes." | "Replace tells you how many tags it will remove before you confirm." |
| "And that's it! Thanks for watching." | "If this direction works for you, reply yes and we start Monday." |
| "We're excited to share some improvements we've made." | "Three things changed on this page." |
| "Users can now leverage filters to navigate to relevant results." | "Type a name. The list narrows as you type." |

## Structure that works

| Part | Length | Job |
|---|---|---|
| Cold open | 10–15 s | The problem today, shown or counted. No logo, no "welcome". The point lands in the first 5–10 s. |
| Context | 1–2 sentences | What was done, by whom, how it was checked. Includes what the old version did well. |
| Feature scenes | 15–45 s each, 3–6 of them | One change each: what it was, what it is now, the evidence. |
| Close | 10–15 s | The overall result in numbers, then one ask. |

A feature scene usually runs: **the situation** (one line) → **the action on screen** (cursor and clicks, narrated briefly) → **the evidence** (a number, a before/after) → **out**.

The last line of the video is the ask. One ask, with who does what by when.

## Writing for the voice

- Spell numbers the way they should be said when the voice might stumble: "three hundred and nine", "twenty to fifty". Then add a `display` entry so captions show "309" and "20 to 50".
- Spell brand names phonetically if needed ("Pie Cyfer"), and fix them in `display` ("Pie Cyfer" → "PieCyfer").
- Pauses: see `voices.md` for the pause and pronunciation markers. Use a pause before a key number and after a result, sparingly; two per scene is plenty.
- Avoid tongue-twisters and runs of sibilants. Avoid abbreviations the voice may spell out ("e.g.", "UI/UX", "vs."); write "for example", "versus".
- Avoid symbols in `say`: write "percent", "and", "to" in place of %, &, →.
- Put the cue word where the action should happen. If the click belongs on "Send", write the sentence so "Send" comes when the cursor can be there.
- Keep each scene's text under ~600 characters; long scenes are hard to cue and tiring to watch.
- Read it aloud. If you run out of breath, the sentence is too long.

## Multi-voice scenes

A second voice works best as a short, real question or reaction ("Where did all the buttons go?"), followed by the narrator's answer on screen. Keep the second voice to one line per scene, and don't use it in every scene. For a two-presenter video, alternate whole scenes and avoid swapping sentence by sentence. The second voice asks what the client would ask; it never praises the product.

## Review rubric

Score the full script before showing it. Anything under 2 gets rewritten.

| Check | 0 | 1 | 2 |
|---|---|---|---|
| Hook | Greeting, logo or setup | Problem stated without a number | Problem or change with a number in the first sentence |
| Evidence | Adjectives | Some numbers, unsourced | Each feature scene has one sourced number or visible fact |
| Plain speech | Several banned phrases | One or two | None; reads like a person talking |
| UI focus | Explains implementation | Mixed | Only what the user sees and does |
| Fairness | Mocks the old version | Ignores it | States what it did well |
| Focus | Scenes with two or more ideas | One overloaded scene | One change per scene |
| Pace | Over 165 wpm or scenes over 45 s | A few long sentences | 140–155 wpm, sentences under 20 words |
| Screen fit | Describes what's visible | Sometimes | Says why it matters while the screen shows what |
| Credit | AI or team mentioned in most scenes | Mentioned where it doesn't explain anything | At most twice, where it explains a result |
| Close | "Thanks for watching" | A summary with no ask | The numbers, then one ask with who and when |

Then run three mechanical passes:

1. **Search for the banned list.** Every hit is rewritten, never excused.
2. **Delete test.** Remove each sentence in turn. If nothing is lost, leave it out.
3. **Aloud test.** Read each scene at speaking pace with a timer. Compare with the scene's target seconds.

## Before you generate voice

Show the full script to the user as plain text, scene by scene, with its title, word count and estimated seconds. Ask for changes now; regenerating voice costs credits, editing text doesn't.
