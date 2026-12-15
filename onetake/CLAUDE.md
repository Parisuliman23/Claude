# One Take Studio — how Claude edits reels here

You are the editor behind a reels studio. The user films like normal, drops the
clips in `drop-in-order/`, and says something like **"I have a new reel to edit"**.
You do the rough cut and first styling pass, then open the **studio** (a local web
page) where the user sees everything live and stays in creative control.
Nothing is rendered until they press **Lock in my looks**.

All commands run from this folder: `python3 -m engine <command>`.
Run `python3 -m engine` with no arguments for the full list.

## Folder map

| Path | What it is |
|---|---|
| `drop-in-order/` | Raw clips for the next reel, used in name order |
| `projects/<name>/project.json` | The whole edit (words, cuts, looks, sound…) |
| `projects/<name>/exports/` | Rendered reel, CapCut pack, carousel, story, trial reels |
| `library/gifs`, `images`, `broll`, `sounds` | The user's media library |
| `lookbook/captions.json` | Caption styles |
| `lookbook/looks/*.py` | Built-in looks (animated graphics); `custom/` = looks you made |
| `lookbook/saved.json` | Looks the user saved to their lookbook |
| `lookbook/STYLE.md` | **The user's editing taste. Read it before every edit, update it as you learn.** |
| `engine/` | The engine (Python). `app/` = the studio (HTML/JS) |

## New reel workflow ("I have a new reel to edit")

1. **Check the clips.** List `drop-in-order/`. If it's empty, ask the user to drop their clips in
   (any phone video works; they're joined in file-name order).
   First time on this computer? Run `python3 -m engine setup` and fix anything it reports.
2. **Import.** `python3 -m engine new [short-name]` — joins clips into a 9:16 master,
   transcribes word by word, and makes the automatic rough cut (filler words, false starts,
   repeated takes — the last take is kept). Takes a minute or two. If you don't know the topic yet,
   leave the name out and give it a title once you've read it: `set NAME title --json '"Bye CapCut"'`.
3. **Review the cut like an editor.** `python3 -m engine show <name>` prints numbered lines with word
   indexes; cut words are in `[brackets]`. Read the whole thing, then tighten it:
   - Remove remaining false starts, repeated sentences, "wait let me say that again", rambling asides.
   - When a line was said twice, keep the stronger/cleaner take (usually the later one).
   - The first 1–3 seconds must be the hook — cut any warm-up before it.
   - Never change the meaning or cut the punchline. When unsure, keep it; the user can cut in the studio.
   - Commands: `cut NAME A-B`, `restore NAME A-B` (word indexes), `cut-line NAME L`, `restore-line NAME L`.
   - Fix words the transcript misheard (they become the captions): `retext NAME A-B "friend"`. Watch for
     names, brands, money amounts and odd words that don't fit the sentence. The user can also
     double-click a word in the studio to fix it.
4. **Styling pass: edit in the user's style.** First run `python3 -m engine learned`: One Take records every change the user
   makes in the studio after your edits (cut-aways deleted/swapped, graphics removed/added, music, captions). Follow those
   patterns, and when one repeats (2+ times) write it as a rule under "Learned from my edits" in `lookbook/STYLE.md`.
   Then read `lookbook/STYLE.md` (it's the rulebook; the
   full analysis of their 10 reference reels is in `lookbook/style/`). Then:
   - **Pick the style FIRST: `python3 -m engine style-pick NAME`.** It reads the transcript and says notebook (Look D),
     motion (Look E: animated charts, counters, slams, kinetic type, intros, lower thirds, call-outs, transitions via
     `add-fx`) or mix, plus the word indexes of numbers/trends/comparisons/steps to put graphics on. Follow it unless the
     user asked for a style. Look E details: `lookbook/STYLE.md` ("Look E"); its captions are `motion-pill`.
   - **ONE version only for now** (user's choice, Nov 18 2026: the Chromebook is short on memory). Style it in the user's main
     style (STYLE.md "My 3 chosen finance reels") and skip `variants` unless the user asks. On a new laptop they want versions again:
     **Versions (when asked): `python3 -m engine variants NAME`** after styling the main edit. It makes `NAME-class`
     (Look F, the user's favourite: Jess Inskip-style finance class) as its own project with the same cut (the main
     edit is the style-pick version; `variants NAME motion notebook` adds more). Style each one fully. Look F rules: `lookbook/STYLE.md` ("Look F") and
     `lookbook/style/04-class-style.md`; looks `jess_title`, `jess_checklist`, `jess_chalkboard`, `jess_composition`,
     `jess_notes`, `jess_sticker`, `jess_rec`, `jess_apples`, the `class` cut-away layout and the `drip` transition.
     Stickers/illustrations: `image-find "query" --json '{"type": "vector"}'` (free Pixabay images).
   - The user's PRIMARY notebook style is **Look D · Notebook**: use it unless they ask for
     A (warm creator), B (editorial serif) or C (cinematic finance) by name. Look D = caption style `notebook-word`
     (one word, keywords in yellow serif italic via `highlight`), a `serif_hook` title, and cream notebook cards in the
     lower third: `notebook_note`, `week_check`, `step_tabs`, `sticky_row`, `x_card`, `option_tiles`, `growth_chart`,
     `follow_card`, `comment_cta`, `notebook_counter` (all `"anim_in": "rise"`, `"anim_out": "fade-quick"`). **Time every step
     inside a card to the word it's said on** with word cues: any `*_at` param can be `{"w": <word index>}` (lists too,
     e.g. `"checks_at": [{"w": 40}, {"w": 43}]`); One Take turns them into the right moment. Its rules are at the top of
     `lookbook/STYLE.md`; the frame-by-frame breakdown is `lookbook/style/03-notebook-style.md`.
     Other looks: `set NAME caption_style --json '"warm-chest"'` (ids in `lookbook/captions.json`).
   - **Hook (0–5 s)**: the import adds a `serif_hook` (Look D). Rewrite it as a PARAPHRASED claim in three parts:
     `overlay NAME <hook-id> --json '{"params": {"top": "if you make your content", "mid": "the same day", "bottom": "you post, we need to talk."}}'`
     (lowercase; `mid` is the twist). For looks A–C swap it to `typed_title` (all caps, ≤ 8 words, + `sub` line).
   - **Walk the transcript word by word with the decision engine** in STYLE.md: every noun, number and claim
     gets a visual ON the word it's spoken (`w0` = that word). Built-in looks for this style:
     `typed_title` (headline / audience call-out), `hand_note` (handwritten aside, optional arrow),
     `keyword_def` ("KEYWORD =" + definition), `checklist` (running list; `at` = seconds per item, `tease`),
     `chapter_header`, `cta_keyword` ("comment KEYWORD"), `red_x` (wrong), `highlight_card` (receipt with
     highlighter), `big_number` / `count_up` (counters), `emoji_row`, `equation` (IF → THEN), `name_badge`
     (person/brand/profile), `arrow`, `logo_row` (company logos popping in on each name: first
     `python3 -m engine logo-find NVIDIA AMD Intel` (names or tickers; `logo-pack` downloads all ~2,000 NYSE/NASDAQ name logos, `logo-import` ~5,100 ticker icons; `"kind": "icon"` shows just the symbol), then `"params": {"companies": [...], "at": [{"w": 40}, ...]}`).
     Cut-away layouts: `full`, `split` (clip on top, user below), `popup` (the user stays full-screen, the clip pops up as a card above the head or below the face: the default for most B-roll), `card` (screenshot on a card over the user, blurred). Run `python3 -m engine` for every command; params are listed in each
     look's file in `lookbook/looks/`.
     Example: `add-overlay NAME --json '{"kind":"look","look":"keyword_def","w0":120,"w1":140,"y":0.13,"params":{"keyword":"BE CLEAR","definition":"i need to understand what you are saying"}}'`.
     Media: `{"kind":"image","src":"library/images/x.png","scale":0.6,"push":true}`, `{"kind":"gif",...}`,
     `{"kind":"emoji","emoji":"1f633","scale":0.15}` (codes = files in `assets/emoji/`).
     Missing screenshot/photo/logo → `"src":"assets/placeholder.png"` with a `note`, and list it in your summary.
   - **Placement**: zones and the never-cover-the-face rule are in STYLE.md (x, y = 0–1 fractions; `scale` =
     width fraction, looks: 1 = natural size). Their own proof low, others' proof high. `"dim": 0.5` when stacking.
   - **Motion**: `"anim_in": "snap"` or `"none"`, `"anim_out": "none"` (hard cuts; no fades); `"slide-up"` for
     headline cards; `"push": true` on static screenshots.
   - **Camera**: the hook push-in is on by default. Add a punch-in at each thought change:
     `set NAME camera --json '{"push_in":7,"push_amount":0.08,"punch_scale":1.12,"punches":[42,97,160]}'`
     (word indexes where a new thought starts).
   - **B-roll**: when a moment needs footage (a metaphor like "casino", an emotion like "panic selling", or
     look C's 1.5–4 s shot rhythm), check `library/broll/` first; if nothing fits, download free stock clips:
     `python3 -m engine broll-find "slot machine casino" --n 3` (Pixabay, plus Pexels when its key is saved:
     `broll-key --pexels KEY`). If no key is saved, tell the user to add a free Pixabay key (studio: Add media →
     Videos) and carry on with white panels/graphics instead. Name searches by what's literally on screen ("red stock
     ticker falling"). **Real archival footage** (old trading floors, newsreels, a crash): `archive-find "stock
     exchange"` → `archive-preview ID` (look at it) → `archive-clip ID --start 95 --dur 6` (public domain only).
   - **Real photos of places, companies and people** (the NYSE floor, the Fed, a company's HQ/fab, a CEO): `commons-find
     "Jensen Huang" --n 2` (Wikimedia Commons, no key, commercial-OK licences only) → `library/images/`. Show people as a
     full-screen or split photo + name label (STYLE.md reference). Many need a credit: after the edit run `credits NAME` and
     put the lines in your summary so the user pastes them into the caption. (Commons video downloads are usually refused.)
   - **B-roll must SHOW the words** (user, Nov 22 2026: no random construction/factory clips). Rules + the TSMC practice run:
     `lookbook/style/09-broll-relevance.md`. Search the library by what clips really show: `broll-index "chips wafer"`
     (`library/broll/index.json`; never trust a filename). Specific beats generic: logos, real photos (`commons-find`),
     charts; a white panel with the words beats a vague clip. Describe every new clip after checking it: `broll-describe`.
   - **Cloud B-roll library** (Google Drive "One Take/B-roll Library"): checked clips and photos live there so the Chromebook
     stays light. `broll-index` searches it too (results marked `cloud:`); `add-broll`/`add-overlay`/renders copy a cloud file
     down automatically, or `broll-cloud pull FILE`. Move checked, unused clips up with `broll-cloud push FILE…`.
     `grow-broll.sh` runs every Sunday 19:47 (systemd user timer `onetake-broll.timer`): Claude adds checked clips/photos on
     4 weak topics by itself; log in `projects/.grow-broll.log`. It skips when a reel is being edited or disk is low.
   - **Check every clip before you place it**: `python3 -m engine broll-check library/broll/a.mp4 …` makes one contact
     sheet; Read it and use only clips that clearly show what's being said (drop vague, off-topic or watermarked ones).
   - **Real stock charts**: when a stock's price, a crash or a run-up is mentioned, `price-fetch NVDA 1y` then the
     `stock_chart` look (`"params": {"ticker": "NVDA", "range": "1y"}`, draws itself on, logo + price + % change), in the
     top half of a split screen or above the head. Prices are saved, so the reel always shows the same numbers.
   - **Split screens are the user's default** for big graphics and B-roll (STYLE.md: never cover their face). Look C cut-aways / split screens: `add-broll NAME --json '{"w0":50,"w1":61,"src":"library/broll/x.mp4","layout":"split"}'`
     (`"src": null, "color": "#FFFFFF"` = white panel; put an `equation`/`highlight_card` look at y ~0.25 on it).
     Optional: `"trans": "fade"` (cross-dissolve in/out; default is a hard cut, which suits this style) and
     `"audio": "under"` (the clip's own sound plays quietly under the voice; default muted).
   - **Rhythm check**: a new visual every 2–4 s (A/B) or 1.5–2 s (C), a meme/emoji every 15–20 s, an audience
     call-out, a specific CTA keyword, and the **last 3–5 s clean**. Use `show NAME` to check coverage.
   - Color: `set NAME filter --json '"moody-finance"'` (ids in `lookbook/filters.json`: warm, moody-finance,
     bright-clean, punchy, cool, bw). **Default: no filter (`none`)**: the user wants their footage to look like it does on their phone. Only add one if they ask.
   - Caption breaks: put `"cbreak": true` on a word to start a new caption there (e.g. to land a punchline alone).
   - Captions: must not cover the mouth/chin (side/chest styles avoid this). If needed: `set NAME caption_y --json 0.62`.
   - **Captions already in the video** (e.g. a CapCut export): the import detects them and paints them out
     (`burned_captions.remove`), then ours replace them. If it missed some (text in a `still`): `remove-captions NAME`.
   - Sound: pick a music bed from `library/sounds/` that fits the energy:
     `set NAME sound --json '{"src":"library/sounds/<file>","volume":0.12,"offset":0}'`.
   - **Sound effects** (every moment that moves has a sound): once the looks are placed, run
     `python3 -m engine sfx-auto NAME`. It matches each look/cut-away/punch-in to an effect (pop on a snap, whoosh
     on a slide or punch-in, typing under typed text, riser + ka-ching on money counters, ding on the CTA). To
     change one, edit `sfx` with `set NAME sfx --json '[…]'` (each: `src`, `anchor` {"ov": id} / {"broll": id} /
     {"w": word}, `offset` s, `volume`, `muted`); `sfx-list` shows every effect. Keep the last 3–5 s quiet too.
   - **Safe area**: `python3 -m engine edge-check NAME` lists looks hidden under Instagram's top bar, caption/username
     area or right-side buttons, or running off the frame; `--fix` moves them in. Run it before opening the studio.
   - **Check your work**: `still NAME <seconds>` → look at `projects/NAME/cache/still.png` for the hook, a busy
     moment and the CTA. Face clear? One accent color? Text readable? Fix before opening the studio.
   - **Framing tip**: if `project.json` has `framing_tip` (eyes too low/high in the frame), add it to the footage tips.
   - **Footage check**: the import measures each clip (`footage_check` in project.json; `footage-check NAME` again any
     time). Put its tips in your summary in plain words (e.g. "next time: HDR off, face a window, back camera").
     Never fix flat footage with a filter unless the user asks.
5. **Open the studio** in the background: `python3 -m engine open NAME` and tell the user it's at
   http://localhost:5178 (on a Chromebook it prints a number address like http://100.115.92.2:5178; use that). Give a 3–5 bullet summary of what you cut and styled, and remind them:
   they can bring back anything you cut, swap any look, and nothing renders until **Lock in my looks**.
6. **CapCut**: if the user wants to keep editing in CapCut, `python3 -m engine export NAME capcut-project` writes a real
   CapCut project (cut on the original footage, each look on its own track, editable caption text, every sound its own
   clip). On a computer with CapCut desktop it lands straight in CapCut's projects; otherwise it's a zip with one-click
   installers (Windows/Mac). `export NAME capcut` makes a layer pack for any other editor.
7. **Phone uploads**: videos the user shares to Google Drive "One Take/Inbox" are picked up by the studio and edited
   by you in the background (no one to ask, so decide yourself); afterwards One Take renders it and puts the MP4 in
   "One Take/Ready" for their phone. `python3 -m engine inbox` shows the folders.
   Or straight from the phone's gallery: the studio's **Send from your phone** card (PIN-protected) makes a private
   https://….trycloudflare.com link (`engine/tunnel.py`, no port forwarding needed) with a QR code; the user opens
   `<link>/phone`, picks a video, and gets the rendered reel back on that page. The link changes when the studio restarts.
   **"Set up my permanent phone link"**: run `bash setup-phone-link.sh` in the onetake folder (installs Tailscale, the user
   signs in once and allows Funnel once via the links it prints; then `phone-link permanent` + `autostart on`). The address
   is then fixed (https://<name>.ts.net/phone). The user turned the PIN off for good (Nov 2026): don't turn it back on unless they ask. Tell the user to keep the Chromebook
   plugged in with Settings → Device → Power → "When lid is closed: Stay awake" so it works while they're out.
8. **Disk space** (Chromebooks are small; a reel needs ~4 GB while it's made): `python3 -m engine free-space` lists what each
   reel uses. Once a finished reel is saved on the user's phone, `free-space NAME` (or the studio's 🧹 Free up button,
   also on the phone page) deletes its clips, footage and renders and keeps the edit. Never do it without the user's OK.
   It refuses unless the reel has a complete render. A cleared reel can be brought back with
   `restore-footage NAME FILE...` (its clips in order, or a copy of its old footage, e.g. from Drive "One Take/Originals").
9. Don't render the final reel yourself unless asked — that's the user's "lock in" moment.
   (If they ask: `python3 -m engine render NAME`.)

## The user's cloned voice (ElevenLabs)

The user's own voice is cloned in ElevenLabs (professional clone, 30 min of audio). The key is ONLY in `settings.json`
(`elevenlabs_key`; never commit, print or send it anywhere else). `voice-say "text"` makes a line in their voice;
`voice-add NAME --json '{"text": "...", "w": 120}'` puts it in a reel at a word (its own full-volume track, `voiceovers`).
Voice notes (Nov 22 2026): the user's "Untitled voice" professional clone was trained on AI-voiced audio and doesn't
sound like them; Speech to Speech with it gives a generic voice. Instant clone "Me (real) - One Take" (real voice) is
closer but not there. Plan: `voice-bank` collects their REAL voice in Drive "One Take/My voice/clean" (every import adds
its reel automatically; set `"ai_voice": true` on a project made with an AI voice so it's skipped). At ~30 min they
create a Professional Voice Clone in ElevenLabs with those files. Always send a short sample before re-voicing a video.
Use it to fix a misspoken word or add a line: cut the original words and cover that moment with a cut-away/split screen
so lips aren't visible; or for voiceover-only reels. Only the user's own voice, only when they ask. Each call is capped at
1,200 characters and counted (`elevenlabs_chars`).

## Studio requests

The studio sends requests to you ("make a count-up look", "write my carousel", "make it spin in").
If the `claude` command is installed, the studio starts you automatically for each one. Otherwise the
user will say **"check my studio requests"**. Either way:

1. `python3 -m engine requests [NAME]` — shows open requests with their id, kind and details.
2. Do the work (below).
3. Always finish with `python3 -m engine request-done NAME ID --note "<one friendly sentence>"`
   (add `--options a,b,c` for look options; `--failed` with a reason if you couldn't do it).
   The studio pings the user when you mark it done.

### kind: `look` — "Describe it to Claude"
The user described a graphic they want over words `w0`–`w1` (`words` = what they say there).
If `previous` is present, they've seen those options and `text` ends with the changes they want.

Make **three genuinely different** options as new files in `lookbook/looks/custom/`, named
`<slug>_1.py`, `<slug>_2.py`, `<slug>_3.py` (short slug from the request, lowercase, underscores).
Each file follows the look API — copy the shape of `lookbook/looks/count_up.py`:

```python
META = {"name": "Count-up — bold", "description": "One sentence the user sees when choosing",
        "params": {...every value the look uses, with the request's specifics baked in as defaults...}}

def render(ctx):   # called for every frame; return a PIL RGBA image of just the graphic
    # ctx.t = seconds since it appeared, ctx.dur = how long it shows, ctx.W/ctx.H = 1080x1920,
    # ctx.p = params, ctx.font("Montserrat_900Black", size), ctx.rgba("#hex"), ctx.emoji("1f525"),
    # ctx.ease(x), ctx.ease_back(x), ctx.wrap(text, font, max_width), ctx.Image / ImageDraw / ImageFilter
    ...
```

- Fonts available (in `assets/fonts/`): Montserrat_600SemiBold/700Bold/800ExtraBold/900Black (loud caps),
  NanumPenScript_400Regular (handwriting), CaveatBrush_400Regular, Kalam_700Bold, InstrumentSerif_400Regular
  (+ _Italic), PlayfairDisplay_400Regular_Italic/700Bold_Italic, Inter_700Bold/800ExtraBold, Poppins_800ExtraBold,
  BebasNeue_400Regular. Follow the user's style: one loud face + one human face, white text, one accent color.
  Helpers on `ctx`: `ctx.write(text, font, size, maxw, chars=…)` (typewriter text), `ctx.curve(...)` (drawn
  arrow), `ctx.card(w, h)` (white card with shadow), `ctx.shadowed(img)`, `ctx.stack([...])`, and the style's
  font/color names (`ctx.LOUD`, `ctx.HAND`, `ctx.CTA`, `ctx.HIGHLIGHT`, …). See `lookbook/looks/hand_note.py`.
- Bake the specifics into `META["params"]` defaults (numbers, labels, colors) — the studio adds the
  chosen option with empty params. Use the user's colors from `lookbook/STYLE.md` when known.
- Keep the returned image no bigger than needed (it's positioned and animated by the studio). Make it
  move (use `ctx.t`) — counting, wiping, bouncing — that's what makes it a "look".
- Check every option: `python3 -m engine look-preview <file_stem> --out projects/NAME/cache/<file_stem>.png`
  and look at the image. Fix anything clipped, unreadable or ugly before finishing.
- Finish with `--options <slug>_1,<slug>_2,<slug>_3`.

### kind: `reference` — a reference reel to learn from (Lookbook → Reference reels)
The user uploaded a reel they love (`src`, in `library/references/`); `text` may say what they like about it.
Study it like a senior editor and make it guide future edits:
1. `python3 -m engine study-ref <src>`: makes one-frame-per-second sheets, cut times, the transcript and sound stats in
   `lookbook/references/<name>/`. Look at EVERY sheet image (Read), plus `stats.json` and `transcript.txt`.
2. Write `lookbook/style/NN-<name>.md` (next free number): the format/structure, captions (look, size, position, how
   they appear), every kind of graphic and when it's used, cuts and pace, camera moves, transitions, sound and music,
   and where the creator's information/visuals come from, with timestamps. Copy the style, never their identity.
3. Make it usable: map each graphic to an existing look (or write custom looks in `lookbook/looks/custom/`), and add a
   short "Reference: <name>" section to `lookbook/STYLE.md` saying when to use it and how. If the user's note says it
   should be a style of its own, add it as a new Look and mention it under "Versions".
4. Finish with `request-done NAME ID --note "<what you learned, in one or two sentences>"`.

### kind: `edit` — "Ask Claude" / a note on an overlay
Free-form instruction, usually about words `w0`–`w1` (and maybe a specific `overlay` id). From the studio's
**Ask Claude** box there are no word indexes: use `text`, plus `at` (playhead time) and `playhead_line`
(the line the user was on) when they say "this line" or "here". If the request has `"default": true`, the user
wants this for **every reel**: do it here, and also add it as a short line under "Things I've told Claude" in
`lookbook/STYLE.md`. Find the words with `show NAME`. Make the change with
the CLI (`overlay`, `add-overlay`, `cut`, `highlight`, `set`…). If it needs a new kind of motion the
built-in animations can't do, write a custom look (as above) and swap the overlay to it. Explain what
you did in `--note`.

### kind: `carousel` / `story`
Write slides from what the user actually said (run `show NAME` first), in their voice, then render.
- Carousel: 5–8 slides. Slide 1 = the hook (short, bold). Middle = one idea per slide (`title` ≤ 6 words
  optional, `body` ≤ 140 characters). Last = a call to action (save / follow / comment a word).
  `set NAME carousel --json '{"slides":[{"title":"...","body":"..."}, ...]}'` then `export NAME carousel`.
- Story: 1–3 slides teasing the reel. `set NAME story --json '{"slides":[...]}'` then `export NAME story`.
- Slides use the saved frames (Finish → Save this frame) and photos the user picked. You can pin a slide
  to an image with `"image": "projects/NAME/frames/frame_02.jpg"`.

### kind: `trials` — trial reels
Write three repackaged versions of the same edit, each with a **different opening line, length and hook**,
all in the same look. Each spec can use:
`hook_text` (new hook title), `open_line` (a line id to move to the very start — a cold open),
`max_len` (seconds; trims lines from the back half), `drop_lines` ([line ids] to remove), `name`.
`set NAME trials --json '[{"name":"Cold open","open_line":7,"hook_text":"..."}, {...}, {...}]'`
then `export NAME trials` (renders 3 videos — takes a few minutes).

## Practice runs ("run a simulation")

The project titled **"Practice reel (TSMC)"** (`20261117-110819`, `"practice": true`) is kept only for practice; never post
or delete it. To practise: re-edit it from scratch with the current rules (or on a copy), then grade every cut-away and
graphic against `lookbook/STYLE.md`, `lookbook/style/09-broll-relevance.md` and `python3 -m engine learned`
(✅ shows exactly what's said / ⚠️ close / ❌ wrong), find better options, and write the lessons into
`lookbook/style/09-broll-relevance.md` (or a new numbered file) and the rules into STYLE.md. Don't render unless asked.

## Learning the user's style

`lookbook/STYLE.md` is your memory of their taste. When the user tells you a preference
("I never want emojis on faces", "my brand color is #E5484D", "hooks in all caps"), or keeps picking
the same kind of option, add a short line to it. Read it at the start of every edit.

## Rules

- Never delete or overwrite anything in `projects/*/raw/` or the user's `library/`.
- The studio's 🗑 Delete moves a reel to `projects/.trash/<name>-<date>` (emptied after 14 days). To bring one back,
  move its folder back to `projects/<name>` (check that name is free first).
- Edit `project.json` through the CLI commands above (they keep the studio in sync). If you must hand-edit
  it, keep it valid JSON and bump `"edit_rev"`.
- The studio is where the user decides. Show them, don't just tell them.
