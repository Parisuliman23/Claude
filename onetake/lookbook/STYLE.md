# My editing style

Claude follows this on every edit. Full detail lives in `lookbook/style/01-style-guide.md` (design system)
and `lookbook/style/02-animation-breakdown.md` (every animation in my 10 reference reels, with timing).
Read this file every time; open those two when you need specifics.

## Core idea
A single person talking to camera. **Every noun, number and claim gets a visual receipt ON THE EXACT WORD
it's spoken.** The edit gets out of the way when the moment is personal.
1. The talking head is the spine. Graphics orbit the speaker.
2. Visuals are triggered by WORDS, not time: set `w0` to the word that triggers it.
3. On-screen text PARAPHRASES the point; it never transcribes it. No full-sentence titles.

## ★★★ DEFAULT (Nov 30 2026): edit EVERY new reel like my TSMC reel, then I tweak
The user's words: "set all my editing styles to be like the TSMC video ... edit in that style". Its whole edit is saved in
`lookbook/references/tsmc-reel/project.json` (look at it when unsure). Use it for every topic, not only finance:
- Captions `cinematic-pill`, sitting ABOVE my head (caption_y ~0.32), no filter, no push-in / punch-ins.
- The main beat MIXES two kinds of cut-away (Dec 14 2026: "not all cutaways", my main video shouldn't keep going smaller
  and larger): mostly POP-UP CARDS (`"layout": "popup"`: I stay full-screen, the clip pops up as a card above my head or
  below my face), and SPLIT SCREENS only for the big moments (numbers, rules, charts on a dark panel). Never more than
  two splits in a row; roughly 2 pop-ups for every split. A new visual every ~3-5 s; B-roll must show the words.
  Details: `lookbook/style/13-popup-cards.md`.
- Hook: `typed_title` in CAPS (<= 8 words) + a small "(bracketed line)" under it, from frame 1, over split B-roll.
- Key phrases get a bold CAPS label with ONE accent word in blue #0444A4 (`logo_row` "title" + "title_accent" when a
  company is named, with its logo tile; otherwise `typed_title` text + sub). Red #FC1404 only for "doesn't / wrong".
- Rules as `equation` panels ("OTHERS DESIGN" -> "TSMC MAKES", accent blue); prices/companies -> real `stock_chart`.
- Money and numbers POP in blue (`money_pop`); lists type out item by item as I say them (`money_pop` label + items, or
  `checklist` "plus" style).
- End on a specific CTA (`cta_keyword`, e.g. "comment the COMPANY"), soft music (~0.06-0.08), `sfx-auto` with whooshes
  only on footage cut-aways.

## ★ Look D · Notebook: MY PRIMARY STYLE (with Look E below; `style-pick` chooses)
Learned frame by frame from my favourite reference reel. Full breakdown: `lookbook/style/03-notebook-style.md`.
The talking head stays clean and natural; the story is told with **cream notebook cards** in the lower third, a
**one-word caption** on the chest, and **one yellow serif-italic keyword** per thought.

**Captions**: `set NAME caption_style --json '"notebook-word"'`. One word at a time, lowercase, Poppins ExtraBold
white with a soft shadow, centred on the chest (the import sets `caption_y` from the face: 0.555 when framed like
the reference, just above the head when the face is low), 2-frame dissolve between words. The ONE word that carries
each sentence (the payoff, a number, a contrast: "steal", "follows", "one", "choosing.") goes yellow serif italic:
`highlight NAME A-B` with that word's index from `show` (about one per sentence, never two in a row).

**Hook (frame 1 to ~3 s)**: `serif_hook` at y 0.185: `top` small white bold line, `mid` the big yellow serif-italic
phrase (the twist), `bottom` small white bold line, e.g. top "if you make your content", mid "the same day",
bottom "you post, we need to talk." It's on screen from the first frame (`anim_in` none) and hard-cuts off.

**Cards** (all `"anim_in": "rise"`, `"anim_out": "fade-quick"`, x ~0.47, **y = the `card_y` that `show` prints** (the import works it out from where the face is: ~0.70 when the
face is high like the reference, above the head when the face is low, e.g. in the car) so the face, the like/comment buttons and the
caption stay clear; one card at a time, each replaced when the thought changes, every ~3–6 s):
| They say… | Card |
|---|---|
| a question, a quote, a note to self, a list of examples | `notebook_note` (grey `label`, serif `title`, handwritten `lines` typed on; `tags` + `legend` to sort them) |
| a routine / "every day" / "the whole week" / a streak | `week_check` (checks land one day at a time; `filled` for today) |
| "step 1… step 6" (a process) | `step_tabs` at y 0.15 for the whole section, one overlay per step with the next `active` |
| 2–4 ideas, rules, types, jobs | `sticky_row` (notes fade in left to right, text fills in on cue; `focus` to dim the others) |
| "never do this", the old way, a blank page | `x_card` (crossed out, with a serif word + handwritten line beside it) |
| choosing between options / formats | `option_tiles` (`pick` turns the chosen one yellow) |
| "the more you do it…", growth, compounding | `growth_chart` (the curve draws itself to a yellow "you" dot) |
| a number, money, days, a result | `notebook_counter` (big serif number counts up on the word, yellow underline, handwritten note) |
| "follow me" | `follow_card` (my photo, name, @handle; the cursor clicks Follow) |
| "comment X" | `comment_cta` (yellow sticky: comment / KEYWORD / what they get), bottom-left, last 2–4 s |
**SYNC EVERYTHING TO MY WORDS (most important rule).** A card arrives on the word where I START talking about it
(`w0`) and leaves when the thought ends (`w1`). Everything INSIDE it happens on the exact word I say it: give any
timing param a word cue `{"w": <word index>}` (optionally `{"w": 57, "dt": 0.1}`) instead of seconds:
- `notebook_note`: `at` = one cue per line (the line types as I start saying it), `title_at`, `tags_at`, `legend_at`
- `week_check`: `checks_at` = one cue per day (the check lands on "Monday", "Tuesday"… or on each thing I list);
  `note_at`, `filled_at`
- `sticky_row`: `appear_at` (each note lands on its word) and `text_at` (its words fill in when I name it); `focus`
- `option_tiles`: `appear_at` per tile, `pick_at` on the one I choose, `under_at`
- `notebook_counter` / `count_up` / `big_number`: `count_at` on the number (it counts while I say it)
- `x_card`: `x_at` on "never"/"don't"/"stop"; `growth_chart`: `draw_at`; `follow_card`: `click_at` on "follow"
Only fall back to seconds when no word fits. Handwriting types at ~30 letters/s; things I list quickly can still
land 2 frames apart (0.067 s), like the reference.

**Palette**: cream paper `#F1EDE3`, ink `#1D1912`, grey labels `#908B86`, tab/day yellow `#F2E07F`, sticky `#EBD56E`,
keyword gold `#EED98A`. Fonts: Poppins (labels/captions), Playfair Display Italic (titles, keywords),
Architects Daughter (handwriting).

**Sound**: sparse and soft. `sfx-auto` gives each card one quiet paper `tap` as it lands, a `paper-swish` when the
step tabs change, and a `click` on the Follow button. No typing sounds, no whooshes on captions. The reference has
no noticeable music: voice only (or a very quiet bed, volume ≤ 0.05).

**Pace & camera**: cut every pause (the reference has only 4 pauses over 1/3 s in 2 minutes, ~4 words/s). Static
camera: no push-ins or punch-ins (`set NAME camera --json '{"push_in":0,"punches":[]}'`). Filter: none (natural).

## ★ Look E · Motion graphics (animated charts, slams, intros, transitions)
Learned from the HyperFrames catalog (charts, kinetic type, title cards, lower thirds, call-outs, transitions).
Clean white data cards, bold sans type, ONE accent (gold `#F5C542`, green `#16A34A` for up, red `#DC2626` for down).
Captions: `motion-pill` (2–3 words, caps, the spoken word on a gold pill). Everything is timed to my words with
word cues, exactly like Look D.

| They say… | Look | Key timing params (use word cues) |
|---|---|---|
| a number, money, a result | `slot_number` (digits roll and land) or `notebook_counter` / `count_up` | `roll_at` / `count_at` on the number |
| growth or decline over time ("debt went to zero", "it compounded") | `line_chart` (`direction` up/down, counts while it draws) | `draw_at` |
| comparing amounts / months / options | `bar_chart` (bars grow one by one, `highlight` the winner) | `bars_at` (one per bar), `grow_at` |
| a percentage, progress, a goal | `progress_ring` | `fill_at` |
| a big claim / "STOP doing this" / a twist | `headline_slam` (lands with a 3-frame shake, whips out) | `land_at`; `accent_words` |
| a punchy phrase said word by word | `kinetic_build` | `words_at` (one per word) |
| this vs that, before/after, myth vs fact | `compare_split` | `left_at`, `right_at`, `verdict_at` |
| introducing myself / a guest / a source | `lower_third` (y ~0.82, x ~0.3) | `open_at` |
| pointing at something on screen | `callout_circle` (place it ON the thing) | `draw_at` |
| a win, "paid it off", "done" | `success_check` + `confetti` | `at` / `burst_at` |
| a DM, a client question, a conversation | `chat_bubbles` | `at` (one per message) |
| the opening of a series / a chapter title | `title_card` (calm intro lockup, first 2–3 s) | — |
**Transitions** (on the word, with `add-fx NAME --json '{"kind": "whip", "w": 57}'`): `whip` (topic change),
`zoom` (punch into the key line), `flash` (cut through white into a reveal), `shake` (impact, a shocking number),
`glitch` (a myth / "wrong"), `light_leak` (warm, emotional moment). Max one every ~5 s; `sfx-auto` adds their sounds.
Place motion cards in the space the face leaves free (`card_y` from `show`, or y ~0.28 above the head).

## ★ Look F · Class (Jess Inskip-style finance class): ALWAYS make one version in this style
Full breakdown: `lookbook/style/04-class-style.md`. Every video is an episode of MY series, with the same bookends.
Captions `class-serif` (small serif fragments typed on with an `_` cursor). Hook = `jess_title`.
| They say… | Look / move |
|---|---|
| the hook (0–2 s) | `jess_title` parts `[{"t": "before you pick an", "s": "serif"}, {"t": "ETF", "s": "red"}]`, `at` = word cues |
| a keyword / term | `jess_title` (red caps + white serif italic words beside it, e.g. MUTUAL *shared* FUND) |
| benefits, a list, steps | `jess_checklist` (ticks land on each item's word: `at`) |
| "class is in session" / "class dismissed" | `jess_title` with `"bell": true` |
| "today's lesson / topic" | `jess_composition` on a red page (`add-broll` `src: null, color: "#8E0C0E"`, `over_captions: true`) |
| a definition, a formula, the series title | `jess_chalkboard` (top half, edge to edge) |
| notes, takeaways, a summary | `jess_notes` (spiral notebook, `==highlight==` words) |
| showing a website / app / screenshot | `add-broll … "layout": "class"` (red page, window on top, me in a soft box below) |
| a joke, a reaction, a metaphor | `jess_sticker` with an image (`image-find`, library, or ask me) every 15–25 s |
| "that's a video for another day" | `jess_rec` |
| "thank you" / outro | `jess_apples` then `jess_title` "class DISMISSED." with the bell |
| a section change | `add-fx` `drip` |
Static camera (no punch-ins), music bed at volume ~0.2, sparse sounds (`sfx-auto`).

## Versions: ONE for now (Nov 18, 2026), two again on my new laptop
Until I get a new laptop, make ONE version per reel, in my main style (the 3 reference reels below). Don't make the class
version unless I ask. When I'm on the new laptop, go back to this:
The main edit is in the `style-pick` style; `python3 -m engine variants NAME` then makes the **class** (Look F)
version of the same cut as its own project (`variants NAME motion notebook` for more). Style each version fully.
I pick my favourite in the studio; the phone page shows all of them.

## Choosing the style for each video (do this first)
Run `python3 -m engine style-pick NAME`. It reads the transcript and picks:
- **notebook** (Look D): steps, routines, tips, lists, a calm story → cream notebook cards + `notebook-word` captions.
- **motion** (Look E): numbers, money, growth/decline, comparisons, results, high energy → charts, counters, slams,
  transitions + `motion-pill` captions.
- **mix**: notebook cards for the steps and motion graphics for the data moments, with `notebook-word` captions.
Follow the pick unless I asked for a specific style. It also prints the word indexes of numbers, trends, comparisons
and steps: put the graphics on those words.

## Pick ONE look per reel (same timing rules, different skin)
| Look | When | Captions (`caption_style`) | Fonts in looks | Rhythm |
|---|---|---|---|---|
| **A · Warm creator** | personal, story, mindset | `warm-chest` (tiny word on the chest) or `warm-hand` (handwritten word beside the face) | heavy caps (`typed_title`, `keyword_def`) + handwriting (`hand_note`, `checklist`) | a new visual every 2–4 s |
| **B · Editorial serif** | teaching a framework, a breakdown | `editorial-serif` (one serif word left of the speaker) | serif/brush: set `font` to `InstrumentSerif_400Regular` / `CaveatBrush_400Regular`; persistent `chapter_header` | every 2–4 s |
| **C · Cinematic finance** | money, data, news | `cinematic-pill` (1–3 words on a dark pill) or `cinematic-bold` | Inter (`Inter_700Bold`, `Inter_800ExtraBold`); `big_number`, `highlight_card`, `equation` | a new shot every 1.5–4 s: split screens and B-roll |

**Default: run `style-pick` and use Look D, Look E or a mix of both.** Only use A/B/C if I ask for that look by name.

## Where things go (y = 0 top, 1 bottom)
- **Zone 1 · y 0.06–0.20** (center ~0.12): hook headline, chapter header, CTA keyword, emoji row, typed asides, numbered list.
- **Zone 2 · y 0.20–0.40** (~0.30), above the head: screenshots, memes, other people's content, charts.
- **Zone 3 · y 0.44–0.70** (~0.57), chest: captions, proof cards "held in hands", keyword slams, recap list.
- **Zone 4 · y 0.70–0.88** (~0.80), lap: picture-in-picture, profile cards (`name_badge`), headline cards.
- **NEVER cover the face.** If you must stack over it, set `"dim": 0.5` on the overlay.
- The speaker's OWN proof sits low (Zone 3/4). Proof about OTHERS sits high (Zone 2).
- Persistent structure (running checklist, chapter header) stays top-left/top-center for the whole section:
  one overlay spanning the section's words, `x` ~0.3 for top-left.
- Check every new look with `still NAME <seconds>`: the face must stay clear and captions must not cover the mouth.

## Color
- ~90% of overlay text is pure white. The set and wardrobe provide the color.
- Accents only with meaning, **max ONE on screen at a time**:
  highlighter yellow `#FCFC04` = "read this part" · CTA yellow `#FCF46C` = comment keyword ·
  signal red `#FC1404` = title/alarm/"wrong" · royal blue `#0444A4` = the smart number/action · green `#044C34` = growth.

## Typography
- Always ONE loud face + ONE human face (+ captions). Never more than 2 typefaces.
- Ellipsis bridges: end a card with "..." and start the next with "..." to carry a sentence across beats.
- Equation cards: `keyword_def` ("BE CLEAR =" + definition) and `equation` ("IF VIX > 30" → "BUY +$800").
- Emphasis by style switch inside a line: a CAPS word in handwriting (YOU), or _underline_ (write `_HABIT_`).
- Keywords/names in quotes: "MY NON-EXPERT LAUNCH".
- Write definitions in the VIEWER's inner voice ("i need to understand what you're trying to say to me").
- Asterisk honesty: fix overstatements on screen (Correlated*, 26x*).

## Motion (all built in)
- Cards, screenshots, emoji, memes: `"anim_in": "snap"` (40→100% in ~3 frames) or `"none"` (hard pop).
  Exit: `"anim_out": "none"` (hard cut on topic change). **No slow fades.**
- Headlines: `typed_title` types at ~33 letters/s, starting on the first spoken word.
- Handwritten asides and list items: `hand_note` / `checklist` type at ~20–25 letters/s (cursor optional).
- Arrows, boxes, ✗: `arrow`, `red_x`, the arrow inside `hand_note` all draw on (0.3–1.0 s, ease-out).
- Counters: `big_number` / `count_up` count with ease-out over ~1.25 s.
- Highlighter: `highlight_card` sweeps left→right over ~0.75 s.
- Any static screenshot/article: `"push": true` (slow push-in the whole time it's on screen).
- News headline cards: `"anim_in": "slide-up"` (0.2 s).
- Receipt stack: several cards with `"dim": 0.5`, one per phrase, all ending on the same word (they clear together).
- CTA keyword: `cta_keyword` double-blinks on, ON the spoken keyword.
- Camera: a slow push-in through the hook (`camera.push_in` 5–10 s, on by default) and a **punch-in (112%) at
  each thought change**: add the word index to `camera.punches` (they toggle in/out).
- Lists ACCUMULATE (never swap items) and clear all at once at the section end.
- **Last 3–5 s: clean**, no graphics (or only the CTA).
- Speech is fast (~185–265 wpm): keep cuts tight.

## Decision engine: what to show for what's said
| They say… | Show (One Take tool) | Where |
|---|---|---|
| A person's name | their photo/reel cover (library image, or `assets/placeholder.png`) or `name_badge` with their photo; TV-style name super for public figures | Zone 2, snap on the name |
| A brand/tool | `name_badge` (logo image if in the library). Repeat it when they say it again | Zone 3 |
| A number they earned/own | their dashboard screenshot (placeholder if missing), or `big_number` | Zone 3 (chest) |
| A number from research | `highlight_card` (article text + highlighted phrase, `push: true`) or `big_number`/`count_up` | Zone 2 |
| "From this… to this" | two cards side by side (x 0.3 and 0.7), each snapping on its "this" | Zone 3 |
| A process/formula | `equation` built term by term (`right_at` = when the result is said) or a `checklist` | Zone 1–2 |
| A list ("first… next… lastly") | `checklist` with `at` = seconds from its start for each item; `tease: true` blurs future items | Zone 1 |
| A section change | `chapter_header`, or an audience call-out with `typed_title` ("IF YOU'RE A…") | Zone 1 |
| A definition/principle | `keyword_def` ("KEYWORD =" + definition in the viewer's voice) | Zone 1 |
| A metaphor (casino, puzzle) | the literal image: emoji (`emoji_row`) or a library image/B-roll | Zone 2 |
| Emotion/reaction | `emoji_row`, or a meme clip/GIF + `hand_note` label | above the head |
| A personal detail | `hand_note` with an `arrow` pointing at it, or a personal photo | beside the face |
| Their past video | its vertical thumbnail (library image) | Zone 4 |
| Contrarian "Wrong." | `red_x` (2 strokes) | Zone 2 |
| An overstatement | a `hand_note` with the asterisk correction | Zone 3 |
| CTA "comment X" | `cta_keyword` (keyword in quotes, biggest type, CTA yellow, + arrow); say what they'll get in `question` | Zone 1 |
| A sincere close | NOTHING. A clean frame | — |
| Look C B-roll/graphic beats | `add-broll` with `"layout": "split"`: top half = clip/image or a white panel (`"src": null, "color": "#FFFFFF"`) with a graphic on it (place the look at y ~0.25); captions sit on the seam automatically | split |

**Missing an asset** (a screenshot, dashboard, photo or logo they mention)? Add an image overlay with
`"src": "assets/placeholder.png"` at the right word and zone, put what's needed in its `note`, and list them in
your summary. The user taps it in the studio → Swap.

## Beat sheet (~60–90 s reel)
1. **Hook 0–5 s**: a paraphrased headline from frame 1 (`typed_title`, Zone 1) + an identity/urgency `sub` line + a proof visual by 2 s.
2. **Credibility 5–20 s**: stacked receipts, name supers, a profile card.
3. **Promise/map ~20–40 s**: a typed paraphrase of the promise + a checklist preview.
4. **Body**: section headers, formula cards, one visual per claim, a meme/emoji every 15–20 s.
5. **Audience call-out**: "IF YOU'RE A… / OR IF YOU'RE A…".
6. **CTA** (at the end, or mid-video at peak attention).
7. **Clean close**: last 3–5 s with no graphics.

## Don'ts
No covering the face. No slow fade-outs. No more than one accent color. No more than 2 typefaces + captions.
No full-sentence titles. Captions never become the main graphic (looks A/B). No generic CTAs: always a
specific keyword in quotes.

## ★ Reference · Split-screen finance explainer (the user's favourite STRUCTURE; use it in every style)
Full breakdown: `lookbook/style/05-split-screen-reference.md`. Whatever look you pick (D, E, F), edit with this rhythm:
- **Split screen is the main beat**: B-roll that literally shows the words in the top half, the user below. Change the
  top clip every 1.5–3 s (several `add-broll … "layout": "split"` back to back, one per phrase).
- **Captions**: small 2–3-word boxed captions on the seam (`cinematic-pill`), unless the style has its own.
- **Screenshots, tables, articles**: in the top half with the key line highlighted, or on a card over the user
  blurred (`"layout": "card"`). Charts on a white panel in the top half.
- **Lists / rings / small charts above the head** on the wall (`checklist` with `"tease": true`, `progress_ring`), y 0.12–0.25.
- **Company names → logos pop in** on each name (`logo_row`; run `logo-find` for each company first).
- **People named → their photo full screen + a big name label** (only photos the user gives you).
- Hook: a held two-line title (+ small bracketed line) over 1-second B-roll cuts or proof images; end: "Comment
  'WORD'" then "+follow". Speaker alone never longer than ~4 s.

## ★ Reference · My own "5 checks before you buy a stock" reel
Full write-up: `lookbook/style/07-my-5-checks-reel.md` (its whole edit: `lookbook/references/my-5-checks-reel/project.json`).
For "N things / N checks / N rules" teaching reels: money-story hook (`typed_title` + red `big_number` loss), a teased
`checklist` that stays top-left and ticks forward one overlay per point, a red `equation` rule card under each point
("CAN'T EXPLAIN IT → DON'T BUY IT"), `hand_note` paraphrases, an emoji off to the side, `keyword_def` for terms,
`red_x` for bad reasons, a punch-in at every point, `cinematic-pill` captions at y 0.65, and a "save this" `cta_keyword`
plus a "tomorrow:…" teaser.

## ★★ Reference · My 3 chosen finance reels (Nov 17, 2026): THE style to edit in
Full breakdown: `lookbook/style/08-nov17-finance-references.md`. The user picked these three reels as the reference for
their style; they override the Notebook/Class looks unless the user asks for those. Edit like them:
- **Hook**: held two-line white title + small (bracketed) line from frame 1, over ~1 s visual cuts, a big number above it.
- **Main beat = split screen**: top half B-roll / white maths panel / article / chart that literally shows the words,
  changing every **1.5–3 s**; full-screen images for big moments. Speaker alone ≤ ~4 s.
- **Captions** `cinematic-pill` (small boxed words on the seam). No punch-ins, no filter, sparse sound, little/no music.
- **Numbers & rules** on white panels in black + blue #0444A4 (`equation`, `big_number`), lists as a **numbered checklist
  above the head with future items blurred** (`checklist` `tease: true`), progress rings and growth lines for %.
- **End**: "Comment 'WORD'" (`cta_keyword`) then "+follow"; a typed recap list if it's a framework.

## ★ Money & lists pop as I say them (I love this, Nov 22 2026)
Every money amount, % or result I say POPS on that exact word (`money_pop`: small → big in ~0.2 s, bright yellow), and when I
list things they TYPE OUT in handwriting one by one as I name them, separate from the captions. When I name a topic or
expense, a tag names it ("MANAGEMENT (keeps 15%)"). It stays until the next topic. COPY ONLY THE MOTION AND TIMING:
keep MY colours and fonts for the tag and list (white text, my dark pill, my reel's font, no handwriting). The popping
AMOUNT itself is big bold BLUE (#0444A4, Montserrat Black, no edge), like my $80,000 counter. Details:
`lookbook/style/10-money-pop-reference.md`. Use it in every style.

## Learned from my edits
(Claude adds rules here when `python3 -m engine learned` shows I keep making the same change.)
- Tighter cuts (Nov 27 2026, studio trims): I shave 0.1-0.3 s off the start of lines ("But before", "You see") and
  the pause after a line ("…every month."). Start each line right on its first word; no breath or lead-in.

## Things I've told Claude
- Colour: keep my footage looking like it does on my phone. No colour filter unless I ask (no faded/lifted looks).
- Split screen over covering my face: any big graphic (chalkboard, definition, list, chart, notes, screenshot) or B-roll
  goes in a SPLIT SCREEN: graphic/clip in the top half, me in the bottom half with my whole face in view. Graphic on a
  panel = `add-broll NAME --json '{"w0":A,"w1":B,"src":null,"color":"#FFFFFF","layout":"split"}'` + the look at y ~0.25;
  footage = `"src": "library/broll/x.mp4", "layout": "split"`. Never lay a large card or chalkboard over my face.
  Small things (captions, a word, an emoji off to the side) can stay on top.
- No light blue accent (#5AB0FF) on hooks or graphics: I don't like it. Use gold `#F5C542` in motion looks.
- Company names (NVIDIA, AMD, Intel…): their logos pop up on screen as I say each one (`logo_row`).
- Video quality comes from filming, not filters: no filter by default. After every import, tell me the footage-check tips (daylight on my face, background with depth, back camera, HDR off). Guide: `lookbook/style/06-clear-footage.md`.
- Re-filmed script (a new take of an earlier reel): edit it FRESH, like a brand-new video, with style-pick and my current preferences. Don't copy the old reel's edit unless I ask (Nov 17, 2026: I didn't like the copied version).
- One version per reel for now, in my reference style (the Chromebook can't handle two). Back to two on a new laptop.
- When I say **"I got a new laptop"**: resume everything paused for the Chromebook (two versions per reel again, heavier work OK).
- Lists/checklists get footage too: when a list pops in (e.g. "TSMC makes chips for: data centers, phones, PCs, cars"),
  give EACH item its own split-screen B-roll clip that cuts in on the same word the item appears (`"at": [{"w": …}]` on the
  list = the cut-away's `w0`). Pick darker clips so the white list text stays readable on top.
- If you HAVE footage/photos of the exact company, person or product I name, USE THAT FIRST (e.g. TSMC's own fab for TSMC).
  Only fall back to the same category when you don't.
- B-roll must match the KIND of thing I'm saying (not necessarily the exact company): TSMC / chip making -> any chip
  factory, clean room or wafer (a different chipmaker's fab is fine); AI -> AI factories / data centers / GPUs;
  compute -> servers, GPUs; data center -> data centers; prices / "the stock went up" -> a real live chart (stock_chart);
  cars -> cars clearly in shot. Never a random construction / generic factory / office clip that's only "close enough".
  If nothing fits, use a panel with the words, a logo or a chart (`lookbook/style/09-broll-relevance.md`).
- Sound: my voice natural and calm (renders: -20 LUFS, no compressor; -14 was "way too loud", -18 with a compressor
  "feels like I'm yelling"). Soft
  background music always (a chill lo-fi track at volume ~0.06). Whooshes only on real footage cut-aways (not on every
  panel or caption), plus soft pops on pops/lists and a ding on the CTA. Fewer, not more.
- Cut-aways: about one every 4-5 s is right (9 in a 43 s reel). When I say "too many", remove only 1-2 of the weakest.
- Every clip I upload goes in: one take of each line, but never drop a line I only said once.
- Ending: end right after my last real sentence (Nov 27 2026: I tried keeping the "what is that?!" reaction at the end,
  then trimmed it off myself in the studio). Reactions/bloopers only if I ask. Still never drop a real line I said once.
- No face retouching (Nov 28 2026: I didn't like how it looked). Don't add skin smoothing / eye / teeth effects unless I ask,
  and only with a real face-outline model (like CapCut's), never a rough face box.
- (Claude adds preferences here as it learns them.)

## Reference: fitness / workout reels (Nov 23 2026)
Gym clips with no talking = a beat-cut montage, not the finance style. Full-screen footage, 3-4 s holds so full reps show,
cuts on the beat, small white bold text with a heavy shadow (no pills, NO italic): "LEG DAY" + a small bold subtitle at the top, one short
lowercase exercise line lower-middle (add the weight if known), "save this for your next leg day" at the end. Music only.
Details: lookbook/style/11-fitness-references.md.

## Reference: screen layout template (Dec 14 2026)
Where things go on screen (full write-up: `lookbook/style/12-layout-template.md`): my eyes about a third of the way down;
graphics in two slots only, ABOVE MY HEAD or ON MY CHEST (never in the top band, side edges, right-side button column or
bottom 20%); captions in the middle. One Take's safe area (`edge-check --fix`) follows it, and every import tells me if
I framed myself too low or too high (`framing_tip`). My TSMC default captions stay above my head unless I ask otherwise.
