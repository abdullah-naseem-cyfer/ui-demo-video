# Storytelling: finding the argument and shaping the video

A demo video is an argument with pictures. The viewer should finish it believing one thing and knowing what you want from them. Decide both before touching the storyboard, and write them into `assets/plan-template.md`.

## Contents
- The one-sentence test
- Finding the argument in a UI
- Choosing scenes
- Hooks
- Frameworks: redesign, feature launch, tutorial, sales demo, stakeholder update
- Closing with an ask
- Fairness, honesty and credit
- Worked example

## The one-sentence test

Fill this in. If you can't, you aren't ready to write.

> After watching, **[audience]** will believe **[one claim with a number]** and will **[one action]**.

Example: "After watching, the operations lead will believe logging a call now takes 2 steps instead of 6, and will approve the pipeline redesign for build."

One main claim. A second is allowed only if it depends on the first. Every scene either proves the claim or gets cut. The cutting test for any line or scene: *if this goes, does the viewer lose the change?* If no, it goes.

## Finding the argument in a UI

Walk the flow in the old version and the new one, and count. Counts you made yourself on the real screens are the strongest material you have, because the client can repeat them.

| Measure | How to count it | Reads well as |
|---|---|---|
| Clicks | Every click and keypress from intent to done. Count both versions the same way. | "Twelve clicks become three." |
| Steps | Distinct things the user must decide or do. | "Six steps, now two." |
| Screens | Page loads, modals and tabs the user passes through. | "Four screens, now one." |
| Fields | Inputs on the form; note how many are required. | "Fifty fields. Eleven are needed." |
| Time | Stopwatch a realistic run, or multiply: steps × times per day. | "About four minutes a call, forty calls a day." |
| Repetition | How often the task happens per day or week. | "Twenty to fifty times a day." |
| Errors prevented | Places the old flow let you go wrong, and what stops it now. | "You can't send without a template now." |
| Visibility | What you had to open to see, and now see at a glance. | "Last contact sits under the name." |
| Things removed | Buttons, columns, menus that are gone or tucked away. | "Thirty-five actions, in five groups." |
| Things that appear only when needed | Bars, panels and menus that show on selection or hover. | "Select a row and the actions appear." |

Rules for evidence:

- **Count both sides with the same method.** If "before" includes the login click, so does "after".
- **Write down the source** of each number (which screen, which run). You will be asked.
- **Multiply small wins by frequency.** Four clicks saved is trivia. Four clicks, forty times a day, is a point.
- **No number you can't show.** If it isn't measured, say what is visible instead. Never invent a percentage.
- **Pick the three strongest numbers.** One headline number for the open and close, one per feature scene at most.

"Cleaning up" counts as evidence. A bulk bar that appears on selection, a column that became a second line, a menu that replaced six buttons: show the calm screen first, then trigger the thing, and say what it replaced.

## Choosing scenes

1. List every change you could show.
2. Score each: does it prove the claim, does the audience do this task often, can it be shown in under 40 seconds, is there a number.
3. Keep the top 3–6. Add an open and a close. That gives 4–8 scenes.
4. Order by importance to the viewer, strongest first after the open. The order the team built things in is irrelevant.
5. Put anything left over in one line at the close ("The same pattern runs through export, tags and enrichment") or leave it out.

| Length | Scenes | Words (at ~145 wpm) | Use for |
|---|---|---|---|
| 45–75 s | 3–4 | 110–180 | One feature, a teaser, a reply in a thread |
| 90–150 s | 5–6 | 215–360 | The default. One flow, before and after |
| 2.5–4 min | 6–8 | 360–580 | A full redesign proposal or a tutorial |
| Over 4 min | split it | | Make two videos |

Engagement holds roughly level up to about five minutes and falls after that; the 60–90 second range does best for single ideas. Shorter is safer whenever the claim allows.

## Hooks

The viewer should know the problem, the change and the payoff inside the first 10 seconds, and the change itself inside 5. No logo sting, no "welcome", no login screen, no agenda before the point.

| Pattern | Use when | Example |
|---|---|---|
| The count | You have a strong before number | "Logging one call today takes six steps. Here it is in two." |
| The day | The task repeats | "A recruiter logs forty calls a day. This is what each one costs." |
| The question the client asked | They raised it themselves | "You asked where the bulk actions went. They're here, when you select something." |
| The result first | The after is visually striking | Open on the new screen: "This is the pipeline now. Same data, half the columns." |
| The honest problem | Fixing something that hurt | "Ravi's row showed no warning, though his email had bounced. It does now." |

Question-led openings perform well when the question is one the audience really has. A question you answer yourself in the next breath is the rhetorical kind that `script-writing.md` bans.

## Frameworks

Timings assume the 90–150 s default. Scale each beat proportionally. Card layouts are in `themes.md`, diagrams in `diagrams.md`, camera effects in `camera.md`, transitions in `assembly.md`.

### (a) Redesign proposal / before and after

Goal: approval to build, or a choice between options.

| # | Beat | Time | On screen | Proof | Example line |
|---|---|---|---|---|---|
| 1 | Cold open: the cost today | 10–15 s | Old screen or a counting card | Headline before number | "Sending one message to a shortlist takes fourteen clicks today." |
| 2 | What was good, and what we did | 8–12 s | Old screen, calm | Scope: screens reviewed | "The old page had everything on it. That was its strength, and its problem. We reviewed all thirty-five actions." |
| 3 | The new screen at rest | 12–20 s | New screen, full view, then one zoom | Things removed | "Same data. Nine columns instead of fourteen." |
| 4–6 | One change per scene | 20–35 s each | Do the task on the real UI | One number each | "Select two rows and the bar appears. Five groups hold all thirty-five actions." |
| 7 | Side by side | 10–15 s | Compare card or before/after flow diagram | Headline before → after | "Fourteen clicks, now four." |
| 8 | Close and ask | 10–15 s | Summary card | The three numbers | "If this direction works for you, we'll start on the build this week." |

Notes: show the old version as it really is, with real layout and no mocking annotations. Use the "before" chip on every old frame and "after" on every new one. If two proposals are compared, give the other one its best case first.

### (b) Feature launch

Goal: the viewer knows what's new and tries it.

| # | Beat | Time | On screen | Proof | Example line |
|---|---|---|---|---|---|
| 1 | The task, and what was missing | 8–12 s | The place in the app where the need shows up | Frequency or pain | "Until now, tagging twenty candidates meant opening twenty profiles." |
| 2 | The feature in one move | 15–25 s | Do it once, start to finish, no detours | Steps | "Select them, choose Tags, pick one. Done." |
| 3 | The detail that makes it safe | 15–25 s | The confirmation, undo or preview | Error prevented | "Replace tells you how many tags it removes before you confirm." |
| 4 | A second use or edge | 15–20 s | Variation | Coverage | "It works the same from a saved search." |
| 5 | Where to find it, and the ask | 8–12 s | Entry point, zoomed | | "It's in the bulk bar from today. Try it on your next shortlist." |

### (c) Onboarding / tutorial

Goal: the viewer can do it alone afterwards. Slower and more literal than the others.

| # | Beat | Time | On screen | Proof | Example line |
|---|---|---|---|---|---|
| 1 | What you'll have at the end | 6–10 s | The finished result | Number of steps | "In four steps you'll have a saved search that updates itself." |
| 2 | Agenda | 4–6 s | Agenda or checklist card | | "Filter, save, share, schedule." |
| 3–6 | One step per scene | 15–30 s each | Step chip ("Step 2 of 4"), one action at a time, cursor slower | What you should see after each step | "Click Save search. Give it a name you'll recognise next month." |
| 7 | Common mistake | 10–15 s | The wrong path and the fix | Error prevented | "If the list is empty, check the owner filter first." |
| 8 | Recap and next step | 8–12 s | Checklist card, all ticked | | "That's the four steps. Next, try sharing it with your team." |

Tutorial rules: name every control exactly as it is labelled on screen. Use the imperative ("Click", "Choose", "Type"). One action per sentence. Pause half a second after each click so the result is seen before the next instruction. Target 130–140 wpm.

### (d) Sales demo

Goal: a next meeting, trial or reply. The viewer doesn't know the product.

| # | Beat | Time | On screen | Proof | Example line |
|---|---|---|---|---|---|
| 1 | Their problem, in their words | 6–10 s | The situation, or a short card | A number from their world | "Your team re-types every candidate into three tools." |
| 2 | What the product is, one line | 5–8 s | The main screen, at rest | | "This is one list that all three read from." |
| 3–5 | Three moments that matter to this buyer | 15–25 s each | Real tasks, their kind of data | One outcome each | "Change the status here and the client's view updates." |
| 6 | Proof | 8–12 s | Stat grid or quote card | A result with a source | "Teams on it log about half the clicks per placement." |
| 7 | One ask | 6–10 s | Closing card with the single next step | | "Reply with a time this week and we'll set it up on your data." |

Sales rules: say "you" more than "we". Three moments, never a tour. Name the buyer's industry or role in the first line if you know it. Only quote results you can source.

### (e) Stakeholder update / sprint review

Goal: the viewer knows what shipped, what's open, and what's needed from them. Plain and brisk.

| # | Beat | Time | On screen | Proof | Example line |
|---|---|---|---|---|---|
| 1 | The headline | 6–10 s | Stat grid: done, in progress, blocked | Counts | "Thirteen items this round. Twelve are done, one is open." |
| 2 | Agenda | 4–6 s | Agenda card | | "The bulk bar, the dialogs, then what's left." |
| 3–5 | What shipped, shown working | 15–30 s each | The real UI doing the thing | Acceptance criteria met | "Bulk actions now live in one bar. Here's Send." |
| 6 | What changed from the plan | 10–15 s | Checklist or compare card | Reason | "We mapped thirty-five actions, where the brief listed thirty-three. Two were missing from the list." |
| 7 | Open items and risks | 10–15 s | Checklist with open marks | | "Two things we couldn't finish. The nine-box names, and the layout check at twelve-eighty." |
| 8 | Decisions needed | 8–12 s | Card with the questions, numbered | | "Two decisions from you by Friday." |

Update rules: say what isn't done as plainly as what is. Departures from the brief get a reason in one sentence. End on the decisions, numbered, so the reply can be "1 yes, 2 no".

## Closing with an ask

- **One ask.** Approve, choose A or B, reply with a time, try it, send the missing content. Two asks get neither.
- **Let the result land first.** Hold the final after-state or the summary numbers for a second before the ask.
- **Say who does what by when.** "If this works, reply yes and we start Monday."
- **Put the ask on screen** as the last card and keep it up for the last 3–4 seconds.
- **No "thanks for watching".** End on the ask.

## Fairness, honesty and credit

- Say what the old version or the other proposal did well, in the scene where you first show it. One sentence is enough.
- Show one honest limit or open item when there is one. A demo with no rough edge reads as a pitch.
- Describe the old UI with facts ("fourteen columns"), never adjectives ("cluttered", "confusing").
- Mention AI agents only where it explains a result, at most twice: "Agents walked every screen and counted the clicks, which is where these numbers come from." Never as a selling point in every scene.
- Use sample data. If real names are on screen, swap or blur them (see `camera.md`).

## Worked example

Brief: redesign proposal for a recruiting pipeline's bulk actions. Audience: the client's operations lead. Length: about 2 minutes. Ask: approve the direction.

One sentence: *After watching, the operations lead will believe every bulk action is now reachable in one bar that appears on selection, and will approve the direction for build.*

Evidence gathered:

| Metric | Before | After | Source |
|---|---|---|---|
| Actions on the page | 35, across 3 buttons and 2 menus | 35 mapped, in 5 groups | Counted on the current page; mapping table |
| Clicks to message a shortlist | 14 | 4 | Walked both flows |
| Table columns at 1280 | 14 | 9 | Both screens |
| Toolbar when nothing is selected | 3 buttons and 2 menus, always visible | Nothing until a row is selected | Both screens |

| # | Scene | Time | On screen | Proof | Draft line |
|---|---|---|---|---|---|
| 1 | Cold open | 12 s | Old pipeline, "Today" chip, slow push in on the toolbar | 35 actions | "This page has thirty-five actions. Three buttons, and two menus that hold the rest." |
| 2 | Credit and scope | 10 s | Diagram: two menus drawn, labels counted on | Method | "It never hid anything, and that's worth keeping. So we mapped all thirty-five before moving one." |
| 3 | The page at rest | 15 s | New pipeline, "Proposal" chip, full view | 14 → 9 columns | "Here's the same list. Nine columns. Last contact sits under the next step, where you read it anyway." |
| 4 | The bar appears | 25 s | Tick two rows, bar slides in, zoom to it | Appears on selection | "Select a candidate and the actions appear. Status, Send, Lists, Enrich, More. Clear the selection and it's gone." |
| 5 | One action end to end | 30 s | Send: review step, skip counts, hand-off | 14 → 4 clicks | "Send shows who will get it and who's skipped, before anything goes out. Four clicks, where it took fourteen." |
| 6 | What's open | 12 s | Checklist card, one open item | Honesty | "One thing is still open. We've sized the table for a twelve-eighty screen and want to check it on yours." |
| 7 | Close and ask | 12 s | Compare card: 35 always on → 5 groups on selection; 14 → 4 | Headline | "Thirty-five actions, five groups, there when you select. If this direction works, reply yes and we'll build it." |

Total about 116 seconds, roughly 280 words.
