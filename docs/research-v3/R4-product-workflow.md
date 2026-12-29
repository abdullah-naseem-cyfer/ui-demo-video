# R4: Product capabilities, agent workflow, distribution, trust

Researched 2026-12-29 in a ~25 minute timebox, against `ui-demo-video` `main` at eb8a572 (v2). This builds on
`docs/competitive-research.md` and `docs/backlog.md`. Evidence that is already there is referenced, not repeated.

**How to read the evidence**
- A URL means it was found in this session (through search results or `gh`). Most demand evidence comes from **vendor
  pages**, and the vendors compete with each other. Read it as "they think it sells", not as proof from users.
- **[unverified]** = from general knowledge, or one secondhand source. Check it before quoting it.
- Prices conflicted between sources in almost every case. Treat them as rough ranges.

**State of the repo (checked):** none of the product-level backlog items are built yet. There is no guide export, no
interactive export, no lock file or `check --strict`, no brand kit file, no locales, no redaction lint and no
`review` command (v3 proposal #5). The repo already has: `check` screenshots per scene, contact `sheet`s, style
presets (`assets/style-presets/`), `install.sh`/`install.ps1` and an AGENTS.md one-liner for other agents. Nothing is
packaged as a plugin.

---

## 0. The one architectural move that unlocks most of this

Most of the "new outputs" and trust features need the same data: **for every action, a clean screenshot, the resolved
element's bounding box, role and text, the narration sentence that owns the cue, and the scene/chapter.** `check`
already replays every action. Have it also write that data:

```
demo.py capture storyboard.json   ->  .demo-work/<name>/steps/steps.json + step-NNN.png
```

`steps.json` then feeds:
- a written guide (§2.1);
- an interactive click-through (§2.2);
- the lock file and stale-UI diff (backlog #4);
- the PII scan (§5);
- a review page (§2.3).

That is five features from one pass, with no new dependency. Build `capture` first. Everything below assumes it.

---

## 1. Capability gap matrix

Fit: **High** = file-based, deterministic, and the agent can do it without a server. **Med** = doable, with a
caveat. **Low** = needs hosting or a third-party SaaS, which goes against what the skill is.
Effort: S under half a day, M 1–2 days, L 3+ days. Impact: 1–5, judged for a team shipping client and sales demos.

| # | Capability | Demand evidence | Competitors | Fit | Effort | Impact |
|---|---|---|---|---|---|---|
| 1 | **Interactive HTML click-through** from the same storyboard | 18% of ~5,000 B2B SaaS sites now have an interactive demo, up 40% YoY; vendor claims a 12% higher conversion than product video; flows with 1–6 steps complete best (Navattic 2026 report, via their blog [vendor]) https://navattic.com/report/state-of-the-interactive-product-demo-2026 . A whole category is priced at $27–$50 per seat, and HTML demos cost ~$350/mo on Supademo [vendor, conflicting] https://supademo.com/blog/storylane-vs-arcade-vs-supademo | Arcade, Supademo, Storylane, Navattic | **High** (one self-contained HTML file, screenshots plus hotspots, no tracking) | M (on top of `capture`) | 5 |
| 2 | **Written step-by-step guide** (MD, HTML, PDF/DOCX) | Scribe and Tango only export on paid plans: PDF, HTML, Markdown and Word at ~$23–35 per seat per month [vendor comparisons, conflicting] https://dubble.so/compare/scribe-pricing , https://www.guidde.com/knowledge-hub/tango-free-plan-limitations-2026 . Clueso, Guidde and Trupeer ship video plus article (competitive-research §1.3) | Scribe, Tango, Guidde, Clueso, Trupeer | **High** | S–M | 5 |
| 3 | **Localisation at scale** (N languages from one storyboard, captions and voice together, language picker in the interactive export) | Supademo translates hotspots, chapters, titles and voiceover into 50+ languages from its $38 tier, using Google Translate https://supademo.com/features/ai-translation . Arcade puts translation on its $50-per-seat Growth plan https://docs.arcade.software/kb/build/interactive-demo/edit/translations . Clueso offers 150+ languages (competitive-research) | Supademo, Arcade, Clueso, Trupeer, HeyGen, Synthesia | **High** (text is data; our cues are phrase-keyed, so `check --lang` fails loudly when a cue phrase is missing) | M | 4 |
| 4 | **Freshness**: lock file, `check --strict`, visual diff, CI re-render on deploy | Vendors admit staleness is the normal failure (Storylane guide; Navattic "Recapture"; Clueso "Auto Updates" is Enterprise only), per competitive-research §1.2. Docs teams build the same thing for screenshots: shot-scraper https://simonwillison.net/2022/Mar/10/shot-scraper/ , visual-docs-playwright https://www.npmjs.com/package/visual-docs-playwright . Baselines should be made in Docker for pixel stability https://argos-ci.com/blog/playwright-visual-regression-testing-ci | Navattic, Clueso (Enterprise) | **High**, and our clearest moat | M | 5 |
| 5 | **Personalised variants** (prospect name, logo, company in the UI and in the voice) | Navattic personalisation: name, role and logo tokens on share links, mapped from Outreach, Salesloft or Apollo variables, with fallbacks https://docs.navattic.com/demos/personalized . Walnut sells per-prospect environments [unverified] | Navattic, Walnut, Storylane | **Med**. Batch render from a CSV is easy. The voice costs money per variant, so put the personalised words in a short separate line (re-voice one sentence) or keep them on screen only | M | 3 |
| 6 | **A/B variants** (two hooks or two CTAs) | About 83 G2 reviews of AI-video tools ask for analytics or A/B testing (competitive-research) | Navattic, Storylane (with analytics) | **Low–Med**. We can render variants, but we cannot measure them. Only worth it as "render variant B", with measurement left to the host | S | 2 |
| 7 | **Chapters, hotspots, CTAs** | Vidyard and Wistia list chapters, in-video CTAs and email gates as hosting features https://www.vidyard.com/?p=324017 , https://www.g2.com/compare/vidyard-vs-wistia . Hotspots are the core of every interactive tool | Wistia, Vidyard, all interactive tools | **High** for `chapters.txt` (YouTube or Loom description), an end-card CTA with a URL and a QR code, and hotspots in the HTML export. **Low** for clickable CTAs inside an MP4 | S | 3 |
| 8 | **Analytics, hosting, share links** | Wistia's lead capture and analytics need its Business plan (~$79/mo); per-person tracking is a ~$250/mo add-on [secondary, conflicting] https://prospeo.io/s/vidyard-vs-wistia | Loom, Wistia, Vidyard, Navattic | **Low**. Do not build it. Produce a **host-ready bundle** (MP4, poster, VTT per language, `chapters.txt`, embed snippet) and leave hosting to Wistia, YouTube or Loom | S (bundle) | 2 |
| 9 | **Review and approval with timestamped comments** | Frame.io has a whole open-source clone category: FreeFrame (MIT, frame-accurate timecoded comments), Clapshot, OpenFrame (approval workflows) https://alternativeto.net/software/frame-io/ , https://github.com/elonen/clapshot | Frame.io, FreeFrame, Clapshot, OpenFrame | **High**. A local `review.html` plays the MP4 next to the scene list. A click adds a comment at the timecode, with an optional box drawn on the frame. Export downloads `review.json`, which the agent reads, maps to scene and cue, and turns into fixes. This closes the loop through files, with no server | M | 5 |
| 10 | **Brand kit per client** | Arcade Brand Kit, Clueso (all plans), Trupeer (Scale and up) — competitive-research. Already backlog #6 | Arcade, Clueso, Trupeer | **High** | S | 4 |
| 11 | **Templates and recipes per demo type** | Trupeer saved "Skills" (voice, music, frame style); Arcade AI generation [vendor] | Trupeer, Arcade | **High**. Starter storyboards per type: launch, redesign before/after, onboarding tutorial, sales tour, release notes, social cut | S | 4 |
| 12 | **Presenter or avatar PiP** | HeyGen API: prepaid per-minute pricing, roughly $0.60–$7.20 per minute depending on the avatar engine, no free API credits since Feb 2026, 10 videos at once (help centre table, labels ambiguous) https://help.heygen.com/en/articles/10060327-heygen-api-pricing-explained . Avatars draw "stiff" complaints (competitive-research) | Synthesia, HeyGen, Screen Studio and Loom (webcam) | **Med**. Accept a user-supplied clip (webcam take or HeyGen render) and composite it as a bubble. Do not call the avatar API by default | M | 2 |
| 13 | **Accessibility**: captions in many languages, transcript, audio description | WCAG 2.x SC 1.2.5 (AA) requires audio description for prerecorded video, unless the existing audio already carries all the important visual information. A second user-selectable described track is technique G78 https://www.w3.org/WAI/WCAG22/Understanding/audio-description-prerecorded | Few demo tools address this [unverified] | **High**. We know every visual event, so the agent can write an AD script into the silences, render it as a second audio track and an extended-AD variant, and export WebVTT per language plus `transcript.md`. Public-sector and enterprise buyers ask for this [unverified] | M | 3 |
| 14 | **PII detection before recording** | Recordly Redact (competitive-research). Microsoft Presidio Image Redactor does OCR plus PII detection, but is beta and "not production ready" https://microsoft.github.io/presidio/image-redactor | Recordly, Scribe (redaction on Pro) | **High** as a lint on DOM text from `capture` (exact, with no OCR needed). An OCR pass over `step-*.png` is optional | S–M | 5 |
| 15 | **Secrets in URLs and storyboards** | No market evidence; this is plain hygiene. Tokens in `?token=` query strings show up in the live address bar of the browser frame | none | **High**. Lint `target.url` and `navigate` targets for credential-like query params, and mask them in the browser-frame address bar | S | 4 |
| 16 | **Consent for voice cloning** | ElevenLabs requires a consent attestation for every clone. Professional cloning makes the speaker record a set statement https://elevenlabs.io/blog/voice-cloning-api . Cloning someone else's voice as a Professional Voice Clone is not allowed even with consent [secondhand] https://www.gend.co/blog/elevenlabs-dubbing-localisation-enterprise | ElevenLabs, HeyGen | **High** as a gate: a `consent` record in the brand kit, with the agent refusing to use a clone of a named person without it | S | 3 |
| 17 | **Logo and trademark use** | Simple Icons licences per mark are already handled (README). Personalised prospect logos raise trademark questions | Navattic uploads logos by hand; one doc mentions a logo API [conflicting] https://docs.navattic.com/demos/personalized | **High** as a note plus a lint: show third-party logos only nominatively ("integrates with"), never as an endorsement, and never put a prospect's logo in public cuts | S | 2 |
| 18 | **One-shot from a URL** (crawl, propose flows, measure steps) | A wave of "URL to video" agents: Opus, invideo, HeyGen, Pippit, plus a May 2026 hackathon "DemoPilot" https://www.opus.pro/agent/workflows/url-to-video-ai , https://lablab.ai/submissions/lrqhp4bn0qw2ff2v5zs306vx . These make marketing reels from page content, not real UI walkthroughs. Pippit's caveat applies: the URL gives source material, but it does not decide which claims to narrate https://www.pippit.ai/blog/product-url-to-video-ai-video-agent | Opus, invideo, HeyGen (marketing); none drive the real app | **High**. We already drive the real app; see §3.1 | M | 4 |
| 19 | **Record once, convert to a storyboard** | Chrome DevTools Recorder exports editable JSON user flows (replayable with `@puppeteer/replay`) https://developer.chrome.com/docs/devtools/recorder/reference . Playwright codegen picks role, text and test-id locators until one element matches https://playwright.dev/docs/codegen . Every Scribe, Guidde and Supademo user starts this way | Scribe, Guidde, Supademo, Clueso (all recording-first) | **High**; see §3.2 | M | 4 |
| 20 | **Vision-judge self-critique with a scored rubric** | Research: rubric-conditioned VLM judges (VideoJudge https://arxiv.org/abs/2509.21451 ; frame nomination in VGI-Bench https://arxiv.org/pdf/2608.19583 ). No product does it for demos. v3 proposal #5 already sketches the pack | none | **High** | S–M | 5 |
| 21 | **Style-preview gallery** | Partly built (`assets/style-presets/`, the three-look step) | Arcade, Trupeer presets | **High**: one HTML page rendering the title card, a diagram and a UI frame in each preset | S | 3 |
| 22 | **Progress UI** | Long runs (voice, then record, then join) with logs only | n/a | **Med**: a `status.json` per run plus a tiny auto-refreshing `progress.html`. Mostly useful to people other than the agent | S | 2 |

---

## 2. The 3 highest-leverage new outputs from the same storyboard

Ranked by (demand x fit) / effort. All three come from `capture` (§0).

### 2.1 Written guide: `demo.py guide` gives `guide.md`, `guide.html`, and optionally `guide.pdf`
- **Why first:** the cheapest of the three (S–M once `capture` exists), the demand is proven by paid tiers (Scribe and
  Tango gate export), and the client asks for "the doc version" right after the video.
- **Content:** one step per `click`, `type` or `press`. The step text comes from an optional `step` field on the
  action, falling back to the narration sentence that owns the cue (with `display` spellings). The screenshot is
  cropped around the bounding box, with the target outlined in the theme accent and blur applied. Chapters become H2s.
  Add a "what this guide does not cover" block from the plan's not-shown list.
- **Formats:** Markdown and a single-file HTML (images inlined as base64). PDF through Playwright `page.pdf()` on the
  HTML, which is free because Chromium is already installed. Skip DOCX unless asked; `pandoc` can do it if it is
  present.
- **Localisation for free:** `--lang de` uses the locale's narration.

### 2.2 Interactive click-through: `demo.py interactive` gives one self-contained `demo.html`
- **Why:** the largest category next to ours (§1 row 1). It also fixes our biggest "lose" in the competitive research
  (video only, no self-pacing).
- **Content:** a screenshot per step with a pulsing hotspot on the box. A tooltip shows the step text, and keyboard
  arrows move next and back. Chapters go in a side menu, with optional per-step audio cut from the voice track by the
  word timings we already have. A language switcher appears when locales exist, and an end-card CTA button links to
  `cta.url`. Stick to Navattic's step budget: warn when a chapter has more than 13 steps.
- **Do not:** capture live HTML (Storylane-style) or add tracking. Screenshots only, so the file always opens.
- **Personalisation hook:** `?company=Acme` URL params fill `{{company}}` tokens in tooltips, with fallbacks. This is
  the Navattic token model with no server (§1 row 5).

### 2.3 Review page: `demo.py review-page` gives `review.html`, and the comments come back as `review.json`
- **Why:** this is the missing half of the approval loop. Today the user gives feedback in chat ("the audio cuts at the
  scene change"), and the agent has to guess the timecode. A frame-accurate comment that maps to scene, cue and action
  turns vague notes into exact fixes. It fits the v2 complaint pattern and the Frame.io demand (§1 row 9).
- **Content:** an `<video>` element next to a chapter list and the script. Click or press `C` to comment at the current
  time, optionally dragging a box on the frame. Comments can be filtered by scene, and an "Approve" button records who
  approved and when. **Download review.json** saves `{t, scene, cue_index, nearest_word, box, text, author}`. The agent
  then runs `demo.py feedback review.json`, which prints each comment with its scene, the cue in force and the
  narration words at that time, so the agent can fix the right line.
- **Why not hosted:** sending the HTML plus MP4 by email or Slack is enough for one client reviewer. Hosting stays out
  of scope.

Runners-up: accessible deliverables (multi-language VTT, `transcript.md`, a described-audio track), and a host-ready
bundle (`chapters.txt`, poster, embed snippet). Both are small and worth doing alongside the three above.

---

## 3. Recommended agent-workflow upgrades

### 3.1 "One-shot from a URL": `demo.py scout <url>` plus a SKILL.md phase
1. **Crawl:** Playwright BFS from the URL, limited by depth, page count and same origin, reusing `storage_state`. Per
   page, save a screenshot, title, headings, landmark roles and interactive elements (role plus accessible name).
   Write `scout/map.json` and a contact sheet of the pages.
2. **Find flows:** the agent (not the script) reads the map and names candidate flows (create X, the bulk action, the
   settings change). This is judgement, so keep it in SKILL.md.
3. **Measure evidence automatically:** for each candidate flow, the agent writes a short throwaway action list, and
   `scout --measure flow.json` replays it and counts clicks, pages, fields and elapsed load time. This replaces the
   hand count in Phase 2 and gives the plan its numbers ("six steps to two").
4. **Propose 3 storyboard options**, each a different framework from `storytelling.md` (for example a 45 s hook-led
   social cut, a 2 min problem-solution tour, a 4 min tutorial). Each option has a scene list, a length estimate and a
   character cost, rendered as `record --draft` thumbnails, so the user picks from pictures.
- **Guardrails:** read-only crawl (no clicks on destructive verbs such as delete, send, pay or submit unless allowed),
  respect `robots.txt` on third-party sites, and stay off production data (Phase 0 privacy rule). Pippit's caveat
  holds: the crawl gives material, and claims still need the user's approval at the plan gate.

### 3.2 Record once, convert to a storyboard: `demo.py import <recording>`
- **Inputs:** Chrome DevTools Recorder JSON (stable, documented, editable, and anyone can make it without installing
  anything) and Playwright codegen output (Python). Codegen's locator choice (role, text, test id, unique match) is
  exactly what our targets need.
- **Mapping:** `click(selector)` becomes `moveclick`; `change` or `fill` becomes `type`; `navigate` becomes
  `navigate`; waits become `after` or `ready`. aria and text selectors become our `label:` and `has:` targets, and CSS
  selectors become `css:`. The output is `scenes[].setup` plus `cues` with **placeholder phrases**. The agent then
  writes narration around the recorded actions and binds each action to a phrase.
- **Why:** the user shows the path once instead of the agent guessing it. This also removes the "silent wrong target"
  risk at the source, because the selectors came from a real click.

### 3.3 Vision-judge critique loop: `demo.py review` (v3 proposal #5) plus a rubric
- Keep the v3 pack (sheets at 0.5 s, boundary frames, freezedetect, ebur128, silencedetect, the sync table) and add a
  **scored rubric** in `references/polish.md`. Score 1–5 per dimension, with anchored levels: subject in focus at the
  word, click landed, no clipping by zoom, frame or crop, no PII or dev UI, caption legibility, diagram reveal in time,
  seam quality, audio level and gaps. Each score needs one sentence of justification and a list of the frames it
  points to (VGI-Bench's "nominate suspicious frames" idea).
- **Loop:** a fresh subagent judges, the builder fixes, and a verification judge re-scores only the flagged scenes.
  Stop when every dimension is 4 or more, or after 2 rounds, and report the remaining scores to the user. Save
  `review/scores.json` so quality is comparable across versions (v1 to v2 to v3).
- **Calibrate once:** score the v1 and v2 showcase cuts plus the user's own complaints about them ("transitions cut",
  "audio trails", "circle looks bad"). The rubric is calibrated when the judge flags those items unprompted.

### 3.4 Templated storyboards per demo type
`demo.py init <folder> --type launch|redesign|tutorial|sales-tour|release-notes|social`. Each template has the
framework, scene skeleton, card layouts, pacing defaults (`camera.intensity`, transition style) and a plan-template
pre-fill. This is cheap, and it reduces the agent's variance between runs more than any prose rule does.

### 3.5 Style-preview gallery
`demo.py styles [--brand brand.json]` renders one HTML page (and a PNG) with a title card, an icon diagram, a
caption over a UI frame and an end card in each preset. If a brand kit is given, the presets are re-tinted with it.
The user picks a style from pictures in Phase 3 rather than from a list of names.

### 3.6 Progress
Each command writes `.demo-work/<name>/status.json` (phase, scene, percent, ETA, last warning). An optional
`progress.html` polls it. The agent tails `status.json` instead of long logs, which keeps its context small. Low
effort, and nice to have.

### 3.7 Workflow glue (small, high value)
- **Variables and batch:** `vars` in the storyboard plus `{{token}}` in `say`, `display`, cards and `target.inject`
  (CSS or text swaps in the app, such as a logo `img[src]`). `demo.py all --vars prospects.csv` writes `out/<row>/`.
  Keep personalised words in their own `lines` entry, so only that clip is re-voiced (the voice cache key already
  works per text).
- **Variant flag:** `scenes[].only: ["A"]`, then `--variant A`, for hook or CTA tests.

---

## 4. Distribution plan

Evidence of how comparable projects ship:
- **anthropics/skills** (213k stars) ships `.claude-plugin/marketplace.json`, which groups skills into plugins
  (checked with `gh`).
- **heygen-com/hyperframes** (116k stars, Apache-2.0, the closest comparable: "write HTML, render video" for Claude
  Code, Codex and Cursor) ships **all of** `.claude-plugin/{plugin,marketplace}.json`, `.codex-plugin/plugin.json`,
  `.cursor-plugin/plugin.json` and `.agents/plugins/marketplace.json`. It installs with `npx skills add
  heygen-com/hyperframes`, `claude plugin marketplace add ...` or `codex plugin marketplace add ...`. It also has a
  CLI (`npx hyperframes init|preview|render`) and an MCP connector in Claude's directory (README, checked with `gh`).
  This is the template to copy.
- The SKILL.md format is an open standard (agentskills.io, Dec 2025), and Codex, Cursor, Gemini CLI and Copilot read
  it from their own folders. Adoption counts and paths differ between secondary sources [unverified]
  https://simonwillison.net/2025/dec/19/agent-skills .
- Claude Code marketplace rules: `.claude-plugin/plugin.json` for the plugin, `.claude-plugin/marketplace.json` for
  the catalogue, and `claude plugin validate` to check them https://code.claude.com/docs/en/plugin-marketplaces .
- The awesome-claude-video-skills index (4.5k stars) is where people browse video skills.

**Plan, in order:**
1. **Plugin manifests (S):** add `.claude-plugin/plugin.json` plus `marketplace.json` (self-hosted marketplace =
   this repo), `.codex-plugin/plugin.json`, `.cursor-plugin/plugin.json` and `.agents/plugins/marketplace.json`, and
   run `claude plugin validate`. Install becomes `claude plugin marketplace add abdullah-naseem-cyfer/ui-demo-video &&
   claude plugin install ui-demo-video@ui-demo-video`. Make sure `npx skills add <repo>` works as well (it reads
   these manifests). Keep `install.sh` for the Python dependencies; the plugin cannot install Chromium by itself, so
   the skill's Phase 0 should run `selftest` and offer the install.
2. **PyPI CLI (M):** package `scripts/` as `ui-demo-video` with a `uidemo` console script (`pipx install
   ui-demo-video`, or `uvx ui-demo-video check sb.json`). This means moving the stage assets into package data and
   making paths relative to the package. It removes the "where is the skill dir" problem for non-Claude agents and for
   CI.
3. **Docker image (S–M):** `FROM mcr.microsoft.com/playwright/python:<pinned>` plus ffmpeg plus fonts (Inter, Noto
   for CJK and RTL locales), published to GHCR. Pinned fonts and Chromium make pixel-stable baselines for the lock
   and visual diff (Argos advice).
4. **GitHub Action (S):** `uses: abdullah-naseem-cyfer/ui-demo-video-action@v1` running in the image, with modes
   `check` (on PRs: strict targets plus a lock diff, posting the changed-target table as a PR comment with
   before/after step crops), `render` (on release tags or deploys: `all` plus guide plus interactive, uploaded as
   artifacts or committed to `docs/`), and a voice key from secrets, only used if the narration hash changed.
   Re-recording is free; re-voicing only happens on text changes.
5. **Listings (S):** submit to awesome-claude-video-skills, skills.sh and other awesome-agent-skills lists, and later
   to the official Claude plugin directory. Add a 30 s README GIF made by the tool itself (already there) plus a
   "made from this storyboard" link.
6. **Later, optional:** an MCP server exposing `check`, `draft`, `record`, `sheet` and `join` as tools, for chat
   clients without a shell. Hyperframes does this. Not needed for Claude Code, Codex or Cursor.

---

## 5. Trust and safety

| Risk | Recommendation | Effort |
|---|---|---|
| Real PII on screen | `check` and `capture` scan **DOM text** per step for emails, phone numbers, card and IBAN-like numbers, people names (from a `sensitive` list in the brand kit) and anything matching `target.sensitive`. Report scene, step and bounding box, and offer to add `target.blur`. Never auto-blur silently (backlog #14 reasoning). Optional `--ocr` uses Presidio Image Redactor on step PNGs to catch canvas or image text, labelled beta | S (DOM), M (OCR) |
| Secrets in URLs and the address bar | Lint `target.url`, `navigate` and `storage_state` paths for `token`, `key`, `sig`, `code` and JWT-like query params. The browser frame's address bar shows a cleaned URL. `storage_state` files are added to `.gitignore` by `init`, and `check` warns if one is tracked by git | S |
| Keys in outputs | Already a rule. Add a grep of `out/` and `.demo-work/` for key prefixes before `join` reports success | S |
| Voice cloning consent | Brand kit `voices[].consent: {speaker, date, method}` is required for any cloned or custom voice ID. The agent refuses to clone a named third party. Link the ElevenLabs attestation rules in `voices.md` | S |
| Third-party logos and trademarks | Logos only nominatively ("works with"). Prospect logos only in private personalised variants, never in public cuts. `check` warns when `vars.logo` is set and the format is social | S |
| Fabricated claims | Phase 2 evidence numbers are measured by `scout --measure` and printed in the plan, so every on-screen number has a source line | in §3.1 |

---

## 6. Top 10 overall (recommended order)

| # | Item | Why now | Effort | Impact |
|---|---|---|---|---|
| 1 | **`capture` pass to `steps.json`** (§0) | Unlocks items 2, 3, 4, 5 and 8 | S–M | 5 |
| 2 | **Freshness: lock file, `check --strict`, `expect`** (backlog #4) | Our clearest moat; staleness is the category's admitted failure | M | 5 |
| 3 | **Written guide export** (§2.1) | Cheapest new deliverable, with paid-tier demand | S–M | 5 |
| 4 | **Vision-judge review with a scored rubric** (§3.3, v3 #5) | Directly answers "we can do much better"; makes quality measurable | S–M | 5 |
| 5 | **PII and secrets lint** (§5) | A single leak costs more than all the polish; it is cheap on top of `capture` | S | 5 |
| 6 | **Local review page plus `feedback` command** (§2.3) | Turns vague notes into exact fixes; closes the approval loop | M | 5 |
| 7 | **Interactive HTML click-through** (§2.2) | The largest adjacent category; covers our "video only" loss | M | 5 |
| 8 | **Plugin manifests (Claude, Codex, Cursor, .agents), Docker image and GitHub Action** (§4) | Copy the hyperframes layout; makes CI re-render real | S + S–M + S | 4 |
| 9 | **Brand kit plus templates per demo type plus style gallery** (backlog #6, §3.4, §3.5) | Consistency across colleagues and clients; less variance between agent runs | S each | 4 |
| 10 | **Record-to-storyboard import and `scout` from a URL** (§3.2, §3.1) | Faster first draft, and measured evidence; attacks our "speed to first video" loss | M + M | 4 |

Next tier: localisation workflow (backlog #10, with locales in the guide and interactive exports), accessibility
bundle (multi-language VTT, transcript, AD track), personalised batch variants, host-ready bundle and `chapters.txt`,
presenter bubble from a user clip, PyPI package.

**Deliberately not recommended:** hosted share links and analytics; an avatar API integration by default; live HTML
capture; A/B measurement. Each needs a server or a SaaS dependency, which goes against the skill's file-based,
pay-only-for-voice position (competitive-research §2.4).

---

## Sources (this session)

- Navattic 2026 report: https://navattic.com/report/state-of-the-interactive-product-demo-2026 ; personalisation docs: https://docs.navattic.com/demos/personalized
- Interactive-demo pricing comparisons [vendor]: https://supademo.com/blog/storylane-vs-arcade-vs-supademo , https://www.arcade.software/post/arcade-pricing , https://www.storylane.io/blog/interactive-demo-software-pricing
- Supademo AI translation: https://supademo.com/features/ai-translation ; Arcade translations: https://docs.arcade.software/kb/build/interactive-demo/edit/translations
- Scribe and Tango export and pricing [vendor comparisons]: https://dubble.so/compare/scribe-pricing , https://www.guidde.com/knowledge-hub/tango-free-plan-limitations-2026
- Docs screenshot automation: https://simonwillison.net/2022/Mar/10/shot-scraper/ , https://www.npmjs.com/package/visual-docs-playwright , https://argos-ci.com/blog/playwright-visual-regression-testing-ci
- Video review tools: https://alternativeto.net/software/frame-io/ , https://github.com/elonen/clapshot
- Hosting features: https://www.vidyard.com/?p=324017 , https://www.g2.com/compare/vidyard-vs-wistia , https://prospeo.io/s/vidyard-vs-wistia
- HeyGen API pricing: https://help.heygen.com/en/articles/10060327-heygen-api-pricing-explained
- ElevenLabs cloning consent: https://elevenlabs.io/blog/voice-cloning-api , https://www.gend.co/blog/elevenlabs-dubbing-localisation-enterprise [secondhand]
- WCAG 1.2.5: https://www.w3.org/WAI/WCAG22/Understanding/audio-description-prerecorded
- Presidio Image Redactor: https://microsoft.github.io/presidio/image-redactor
- URL-to-video agents: https://www.opus.pro/agent/workflows/url-to-video-ai , https://lablab.ai/submissions/lrqhp4bn0qw2ff2v5zs306vx , https://www.pippit.ai/blog/product-url-to-video-ai-video-agent
- Recorders: https://developer.chrome.com/docs/devtools/recorder/reference , https://playwright.dev/docs/codegen
- VLM judges: https://arxiv.org/abs/2509.21451 , https://arxiv.org/pdf/2608.19583
- Distribution: https://code.claude.com/docs/en/plugin-marketplaces , https://simonwillison.net/2025/dec/19/agent-skills , `gh api repos/anthropics/skills` (marketplace.json), `gh api repos/heygen-com/hyperframes` (plugin manifests, README install section)
