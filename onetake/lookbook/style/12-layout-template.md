# Screen layout template (reference reel, Dec 14 2026)

The user sent a 23 s talking-head reel that teaches WHERE things go on a reel screen (`library/references/ref-dec14.mp4`,
study in `lookbook/references/ref-dec14/`). It's a layout lesson, not an editing style: copy the zones, not the creator.

## The template (fractions of the 9:16 frame, y = 0 top)
| Element | Never | Instead |
|---|---|---|
| Eye line | at the very top (~0.22) | about a third down (~0.33) |
| Captions | at the bottom (~0.78) | the middle / chest (~0.50-0.55) |
| Images, graphics | top band, side edges, bottom | ABOVE THE HEAD (~0.10-0.20, centred) or ON THE CHEST (~0.55-0.65, centred) |
| Anything | right column (x > ~0.86, from ~0.45 down: like / comment / share) or bottom ~20% (username + description) | |

How the reel shows it: red overlay boxes on the forbidden zones as he names them, green dashed boxes for the good slots,
a green band on the eye line, a tan highlight box behind the caption in the "this simple template…" summary. Captions are
small white 2-3 word chunks at chest height; "never" words briefly in red. 4 cuts in 23 s, no B-roll, voice only (no
music under the voice). Ends with "follow the best marketer in the world" over his Instagram profile card at the top.

## What One Take does with it
- `finish.SAFE` (edge-check) keeps the top band (0.07) and side edges (0.04) clearer; bottom 0.80 and the right-side buttons
  (x > 0.86 below y 0.45) as before. Always run `edge-check NAME --fix`.
- Every import measures the eye line (`focus`): if the eyes are about halfway down or lower, or near the top, the import
  log and `project.json` get a `framing_tip`. Put it in the summary with the footage tips.
- Placing graphics without a split screen: prefer the slot ABOVE THE HEAD; the chest slot only for small things that
  don't cover the mouth. With the user's split screens (TSMC default) the top half is the "above the head" slot.
- Captions: the TSMC default keeps small boxed captions just above the head / on the split seam (the user's own choice);
  this template's chest captions are the alternative if the user asks for "captions in the middle".
