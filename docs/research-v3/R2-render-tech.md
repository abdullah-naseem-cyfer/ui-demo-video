# R2: Render and capture technology for ui-demo-video v3

**Verdict:** frame-stepped capture is **feasible today**. We proved it on our own stage with the acme-orders app.
- **Method:** a small JS virtual-clock shim (the HyperFrames/timesnap approach) plus a per-frame `Page.captureScreenshot`.
- **Timing:** each frame advanced both the stage clock and the app-iframe clock by exactly 16.667 ms, with zero jitter. Today's pipeline shows about ±40 ms.
- **Cost:** about 2.25× real time per scene at 60 fps with JPEG frames. Across 4 parallel scene workers, that comes to roughly 0.6× real time.
- **What does not work:** Chrome's built-in CDP virtual time, as Playwright drives it.

All spike code is in `scratchpad/r2/` (session temp folder). No repo files were changed.

---

## 1. Findings, with sources

### 1.1 Deterministic frame stepping: the options

| Approach | How it works | Status for us |
|---|---|---|
| CDP `Emulation.setVirtualTimePolicy` | Chrome's scheduler runs on a virtual clock and advances in budgets ([Emulation.pdl](https://github.com/ChromeDevTools/devtools-protocol/blob/master/pdl/domains/Emulation.pdl)). | **Failed in our spike.** `Page.captureScreenshot` returns *"Unable to capture screenshot"* while virtual time is paused (Playwright 1.66, default headless). A Chromium engineer says virtual time and manual frame control are "not supported in the new headless" and exist only in chrome-headless-shell, unofficially ([headless-dev, 2024-11](https://groups.google.com/a/chromium.org/g/headless-dev/c/WgNE0CAlx-8)). Old headless was removed in Chrome 132 ([blog](https://developer.chrome.com/blog/removing-headless-old-from-chrome)). |
| CDP `HeadlessExperimental.beginFrame` | You drive the compositor yourself, and each frame can return a screenshot plus a `hasDamage` flag. It needs the target created with BeginFrameControl, plus `--deterministic-mode` / `--enable-begin-frame-control` / `--run-all-compositor-stages-before-draw` ([pdl](https://github.com/ChromeDevTools/devtools-protocol/blob/master/pdl/domains/HeadlessExperimental.pdl)). | Works only in headless-shell. It **refuses `--site-per-process`**, so out-of-process (cross-site) iframes are not supported ([command_line_handler.cc](https://github.com/chromium/chromium/blob/main/headless/lib/browser/command_line_handler.cc)). Playwright does not create targets with BeginFrameControl, so we would need a raw-CDP launch path. HyperFrames uses it on Linux by default, opt-in on Windows, never on macOS, and runs a probe on every release because it keeps breaking (`packages/aws-lambda/scripts/probe-beginframe.ts`). **Not worth it for us.** |
| **JS clock shim + animation seek** (HyperFrames runtime, timesnap) | Before any page script runs, replace `Date`, `performance.now`, `setTimeout/Interval` and `requestAnimationFrame` with a virtual clock. Each frame, call `pause()` and then set `currentTime` on every `document.getAnimations()` entry. Then screenshot. ([HyperFrames determinism](https://github.com/heygen-com/hyperframes/blob/main/docs/concepts/determinism.mdx), [css adapter](https://github.com/heygen-com/hyperframes/blob/main/packages/core/src/runtime/adapters/css.ts), [timesnap](https://github.com/tungs/timesnap)) | **Works. This is the spike's method.** It runs in stock Playwright on every OS and covers same-origin iframes because the init script runs in each frame. timesnap does not handle CSS animations ("will likely not render as intended") and has not been maintained since 2022. HyperFrames adds the `getAnimations()` seek, which is the part that makes CSS work. |
| Remotion | Renders frame by frame: `window.remotion_setFrame(f)`, then waits for `remotion_renderReady` and `fonts.ready`, then screenshots with `optimizeForSpeed` ([seek-to-frame.ts](https://github.com/remotion-dev/remotion/blob/main/packages/renderer/src/seek-to-frame.ts)). | Built for content written as React functions of the frame number. **CSS transitions, keyframes and timers flicker and are unsupported** ([docs](https://www.remotion.dev/docs/troubleshooting/css-animations)), so it cannot drive a live SPA. Its licence is free only for individuals and companies of up to 3 people; otherwise a paid company licence ([pricing](https://www.remotion.dev/docs/license/pricing)). |
| Revideo / Motion Canvas | Canvas-drawn scenes from TypeScript generators, exported one frame at a time. | Same mismatch: they draw their own scenes and cannot record a real app. Revideo is MIT ([repo](https://github.com/midrender/revideo)). |

**How each approach handles the hard cases:**
- **CSS transitions and animations.** Seek through `getAnimations()`: pause first, then set `currentTime`. Seek pseudo-element animations too; HyperFrames skips them, but we need them for View Transitions.
- **`requestAnimationFrame`.** Queue the callbacks and flush them once per virtual frame.
- **`<video>`.** HyperFrames pre-extracts frames with ffmpeg and swaps each `<video>` for an `<img>`. Our stage only shows `<video>` in `media` scenes, so in v3 we can do the same or set `currentTime` per frame.
- **`Math.random`.** HyperFrames reseeds it each frame. We don't need that, because the same storyboard only has to give the same timing, not identical pixels.

### 1.2 What breaks with the shim (a real SPA with its own timers)
- **Network.** `fetch`/XHR resolve in real time, so a response lands on whatever virtual frame is current. Video time then simply "waits" on a slow response. That is still deterministic relative to the cues, because each cue fires at an exact frame. Optional improvement: hold the clock while requests are in flight. Count them with `page.on('request'/'requestfinished')` and stop advancing until the count is 0. This mirrors `pauseIfNetworkFetchesPending`.
- **`setTimeout` in the app.** It is virtualised (the shim runs in every same-origin frame), so toasts, debounces and pollers fire at their exact virtual times. Ids from timers created before arming are kept, and `clearTimeout` clears both real and virtual timers.
- **Things the shim does not cover:**
  - cross-origin iframes (the init script runs there, but `__vt.kids()` can't reach in, so they need a CDP session per frame);
  - Web Workers, `MessageChannel`-based schedulers (React's scheduler uses `MessageChannel` for work but still renders correctly), WebSockets pushing live data, and `<canvas>` libraries that read `performance.now` inside workers;
  - long-running JS: real CPU time does not count, which is good.
- **CSS transition start.** A transition becomes visible **one frame after** the style change. Real Chrome does the same: it starts on the next animation frame. JS-driven stage elements (cursor, camera, captions) show up in the same frame.
- **Login and storage state** are unaffected.

### 1.3 Quality
- **PNG vs JPEG.** PNG frames: 117 ms per frame, 16.6 MB per second of video. JPEG q92: 37.5 ms per frame, 7.2 MB/s. HyperFrames defaults to JPEG q80 with PNG optional; Remotion defaults to JPEG q80. **Use JPEG q92–95 for drafts and normal renders, and PNG for `--master`.** The capture is then encoded to 4:2:0 H.264 anyway, so the JPEG artefacts at q92 sit below the encoder's own loss.
- **deviceScaleFactor 2.** Plain `captureScreenshot` at scale 2 still returned 1920×1080 in headless. Getting 2× needs `clip: {…, scale: 2}`; that is untested and is a v3 to-do. Supersampling (render at 2× and downscale with lanczos) gives cleaner text anti-aliasing and thin lines. It costs about 2–3× in capture time and 4× in PNG bytes. Worth it only for zoomed camera shots: render 2× when `cam.s > 1.3`.
- **Motion blur by sub-frame accumulation** (tested, 4 sub-frames). It costs 4× (325 ms per output frame, 19× real time). With a 6,000 px/s cursor sweep, 4 sub-frames give **four distinct ghost cursors (strobing), not a smooth streak**; see `keep/blur_cmp.png`. A cursor moving more than about 30 px per sub-frame needs 8–16 sub-frames. Recommendation: **adaptive blur.** Render sub-frames only on frames where cursor or camera velocity is above a threshold (the stage knows both), with N = ceil(px_per_frame / 25), capped at 16. Typical scenes have fewer than 10% fast frames, so the overall cost is about 1.5–2×. It also replaces the stage's fake `cghost` trail with true blur on camera pans, which is where blur matters most.
- **Colour.** Tag BT.709 everywhere, as HyperFrames does with `colorprim=bt709:transfer=bt709:colormatrix=bt709`. Convert with `scale=out_color_matrix=bt709:out_range=tv`. Without an explicit matrix, swscale picks the matrix based on pixel format and may use 601, which shifts colours slightly. Today `assemble.py` sets `-color_range tv` but no matrix, primaries or transfer tags. Launch Chrome with `--force-color-profile=srgb`, as HyperFrames does on every launch, so captures are not tinted by the host monitor's profile.
- **x264 for UI content** (measured on our 180 PNG frames, SSIM against the source):

| Setting | Size | SSIM |
|---|---|---|
| yuv420p, CRF 18, medium (today) | 149 KB | 0.99428 |
| yuv420p, CRF 16, slow, `tune=animation` | 163 KB | 0.99486 |
| yuv420p, CRF 16, slow, `aq-mode=3:aq-strength=0.8:deblock=1,1` (HyperFrames) | 179 KB | 0.99487 |
| **yuv444p**, CRF 18, medium | 180 KB | **0.99691** |

  4:4:4 is the only big step up: coloured text and thin coloured lines keep their chroma. But High 4:4:4 does not play in QuickTime or Firefox on macOS, and 10-bit fails in Firefox on Windows ([ASWF encoding guide](https://academysoftwarefoundation.github.io/EncodingGuidelines/Encodeh264.html)). So **ship 4:2:0 8-bit at CRF 16 with `tune=animation`** (built for flat colour areas), and offer `--master` as yuv444p or ProRes 4444 for editors.
- **Intermediates.** Today every scene is encoded to x264 CRF 18 and then re-encoded in `assemble.py`, which is a generation loss. Instead, write scene segments as **lossless intermediates**: x264 `-qp 0` with `-preset ultrafast` (fast and large) or ProRes 422 HQ, and encode once at the final join.

### 1.4 Compositing beyond ffmpeg xfade
- **CSS 3D perspective of the app frame** (`perspective` + `rotateX/Y` on `#frame`). Chrome rasterises it in software when headless: no GPU, but it works. Measured capture cost is low because the screenshot path is the same; it is the transform that costs. Make it deterministic by animating it with the stage's own spring loop or with `Element.animate()`, both of which the shim steps. Note that 3D transforms bypass `--disable-lcd-text` issues but blur text slightly while tilted, so tilt only during transitions.
- **Masks and luma-matte transitions.** Inside the stage, use `mask-image` or `clip-path` animations (circle wipes, shape reveals, gradient luma wipes). The shim makes them frame-exact. In ffmpeg, `xfade=custom` or `maskedmerge` with a rendered matte works too, but in-stage is simpler and allows content-aware wipes, such as a mask that expands from the clicked element.
- **Shared-element morphs.** The View Transitions API works on the stage when a scene changes its own DOM: `document.startViewTransition(() => swapToNextScene())`. Its animations live on `::view-transition-*` pseudo-elements and can be paused and seeked through `document.getAnimations()`, as the WPT test does ([paused-animation-at-end.html](https://github.com/web-platform-tests/wpt/blob/master/css/css-view-transitions/paused-animation-at-end.html)). Two caveats:
  - you must wait for `transition.ready`, because the snapshot is taken asynchronously;
  - our shim must not skip `effect.pseudoElement`, which HyperFrames does skip.

  To morph across scenes (each scene is a separate browser today), render the boundary in one page: freeze the last frame of scene A as an `<img>` in the stage, then View Transition into scene B. FLIP by hand, using `getBoundingClientRect` and a WAAPI transform, is the fallback and is just as deterministic.
- **Remotion as an optional compositor.** Not recommended. Its licence is paid for companies with more than 3 people, and everything above can be done in our own stage with the same frame-stepper.

### 1.5 Performance

| Pipeline | Cost per 1 min of 1080p video |
|---|---|
| Today: real-time screencast | about 60 s of capture per scene (1×) plus about 10–20 s of x264 encoding |
| Frame-stepped, 60 fps, JPEG q92, 1 worker | about 135 s (2.25×) |
| Frame-stepped, 30 fps, JPEG | about 70 s (1.1×), estimated from the measured per-frame cost |
| Frame-stepped, 60 fps, PNG | about 420 s (7×) |
| Frame-stepped, 60 fps, JPEG, **4 parallel scene workers** (12 cores here) | **about 35–45 s (0.6–0.75×)**, estimated; HyperFrames says 4 workers is "usually the sweet spot" |
| Adaptive motion blur | adds about 1.5–2× on top |

Parallelism comes free: scenes are already independent browsers (`open_stage` per scene). Unlike real-time capture, a frame-stepped worker can't drop frames under CPU load, so running in parallel costs no quality.

---

## 2. Spike results (measured, Windows 11, 12 cores, Playwright 1.66 headless Chromium)

Files: `vtshim.js` (65 lines), `spike_shim.py`, `spike_vt.py`, `keep/sheet.png`, `keep/blur_cmp.png`, `enc_*.mp4`.

| Test | Result |
|---|---|
| CDP virtual time (`setVirtualTimePolicy` pause/advance + `captureScreenshot`) | **Fails**: "Unable to capture screenshot" on the first frame (an earlier variant with `optimizeForSpeed` hung). |
| Shim: stage `performance.now` step per frame | **16.667 / 16.667 / 16.667 ms** (min / mean / max over 180 frames): zero jitter |
| Shim: app-iframe `performance.now` step | **16.667 / 16.667 / 16.667 ms** |
| Cue accuracy | Each cue fires on its exact frame (quantised to 16.7 ms by construction). JS-driven effects show in the same frame; CSS transitions start one frame later, as in real Chrome. |
| CSS transition (caption fade-in, 220 ms, cubic-bezier) | Curve per frame: 0, 0.399, 0.65, 0.795, 0.88, 0.93, 0.96, 0.978, 0.989, 0.995, 0.998, 0.999, 1.0, reaching 1.0 after 13 frames (~217 ms). Exact. |
| Scripted move and click in the app iframe | Cursor moves, the click opens "Edit order 1048", and the caption fades out at 2.4 s (`keep/sheet.png`). |
| Speed at 60 fps, PNG | 117 ms per frame, **7.0× real time**, 16.6 MB per second of video |
| Speed at 60 fps, JPEG q92 | 37.5 ms per frame, **2.25× real time**, 7.2 MB/s |
| Speed at 60 fps, scale 2, JPEG | 41 ms per frame, but output was still 1920×1080; needs `clip.scale` |
| 4-sub-frame motion blur | 325 ms per frame (19.5× real time). Four discrete ghosts on a 6,000 px/s sweep, so adaptive N of 8–16 is needed. |
| x264 encode of 3 s at 60 fps | 1.5–1.9 s for every variant; see the SSIM table above |

---

## 3. Recommended architecture change, step by step

1. **`scripts/vtshim.js`** (port the spike file). Add pseudo-element seeking for View Transitions, and an in-flight-request hold.
2. **`open_stage(..., stepped=True)`.** Run `ctx.add_init_script(path=vtshim.js)` *before* `new_page`; this is the passthrough mode until arming. Launch with `--force-color-profile=srgb --font-render-hinting=none --disable-partial-raster` (the HyperFrames flags).
3. **`cmd_record` stepped loop.**
   - Replace the wall-clock `while` loop and the screencast with: `__vt.arm()`, then for each frame *i*, (a) evaluate every cue with `t <= i/fps`, (b) take a screenshot, (c) call `__vt.advance(1000/fps)`.
   - Drop `PAINT` and the pre-t0 frame hacks, because frame *i* is time *i/fps* by construction.
   - Pipe JPEG bytes directly into `ffmpeg -f image2pipe -framerate 60 -i -`, so there are no files on disk and no concat list.
   - `nowait` stays as it is: promises resolve inside `advance`.
4. **Lossless scene intermediates.** Write segments as `-c:v libx264 -qp 0 -preset ultrafast` (or ProRes), and encode once in `assemble.py`.
5. **Final encode.** Use `-crf 16 -preset slow -tune animation -pix_fmt yuv420p` with `-vf scale=out_color_matrix=bt709:out_range=tv` and `-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv`. Add a `--master` flag for yuv444p or ProRes 4444 output.
6. **Parallel scene rendering.** Use `concurrent.futures.ProcessPoolExecutor(max_workers=min(4, cpus//2))`, one Playwright instance per worker. Keep `--draft` on the old real-time path as a fallback (use `--realtime`) for apps the shim can't step: cross-origin iframes, workers, WebSockets.
7. **Adaptive motion blur.** The stage exposes `D.speed()`, the cursor and camera px per frame. The recorder renders N sub-frames when the speed is above the threshold and averages them in numpy, or with ffmpeg `tmix` on the sub-frame stream.
8. **In-stage transitions** (follow-up). Add `D.exit/D.enter` mask, luma, 3D and View Transition kinds, now frame-exact, and render scene boundaries in-stage instead of with xfade.
9. **Synctest.** Re-run it. Expected jitter goes from ±40 ms to 0 ms, plus one frame of transition latency for CSS.

---

## 4. Risks, effort and gains

| Item | Effort | Gain | Risk |
|---|---|---|---|
| Shim + stepped `cmd_record` (steps 1–3) | **M** | Zero A/V jitter; no dropped frames under load; enables 60 fps; makes sync-by-construction possible | Apps using Workers, WebSockets, cross-origin iframes or `MessageChannel` timing may misbehave, so keep `--realtime` as a fallback. Network latency becomes visible as "frozen" video time unless the request hold is added. |
| Lossless intermediates + one final encode (step 4) | **S** | Removes one generation loss | Larger temporary files |
| BT.709 tagging + sRGB profile + CRF 16 `tune=animation` (step 5) | **S** | Correct colour on every player; crisper flat-colour UI | None |
| Parallel scene workers (step 6) | **S–M** | About 3× faster renders; frame-stepped at 60 fps ends up below real time | RAM: about 300–500 MB per Chromium |
| Adaptive motion blur (step 7) | **M** | Pans and cursor flicks look filmed, not screen-recorded | Too few sub-frames strobe; needs an N-from-speed rule. 2–16× cost on fast frames |
| In-stage mask, 3D and View Transition transitions (step 8) | **L** | Studio-style seams that ffmpeg xfade can't make | View Transition snapshots are asynchronous; cross-scene morphs need the boundary rendered in one page |
| 2× supersampling on zoomed shots | **S** | Sharper text when the camera is zoomed | 2–3× capture cost; `clip.scale` untested |
| beginFrame / headless-shell | **L** | Compositor-exact frames | Unsupported, breaks across releases, no cross-site iframes. **Skip.** |
| Remotion compositor | **M** | — | Paid licence for companies over 3 people, and it can't drive a live SPA. **Skip.** |
