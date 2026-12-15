# Pop-up cards instead of constant split screens (reference reel, Dec 14 2026)

The user (Dec 14 2026): "I want to change the constant cutaways and my main video going from smaller and larger. I like
how the images pop up like this sometimes, so it's not all cutaways." Reference: `library/references/ref-dec14b.mp4`
(study in `lookbook/references/ref-dec14b/`, a "10/10 networking questions" talking-head reel).

## What the reference does
- The speaker stays FULL-SCREEN for the whole reel (never shrinks into a split).
- A landscape B-roll clip pops up as a card ~90% of the width, rounded, in the free space (there: over her lap, below
  the face). A new card every ~2.5-6 s, hard cuts between cards, a card up almost the whole time.
- A small two-line white title at the top for the first ~3.5 s; single-word white captions on the chest just above the
  card; soft music under the voice; the last second clean (no card).

## How One Take does it
- Cut-away layout `"popup"`: `add-broll NAME --json '{"w0":..,"w1":..,"src":"library/broll/x.mp4","layout":"popup"}'`
  (`"src": null` = a dark card for a graphic look). The card is 16:9, 90% wide, pops in over 0.15 s, cuts out.
- Where it goes (`timeline.popup_geom`): eyes about a third down or higher -> the card BELOW the face (centre y 0.66),
  captions just above it; eyes lower (the user's usual framing, ~0.55) -> the card ABOVE the head (centre y 0.22),
  captions on the chest (~0.75). Never covers the face.
- Studio: tap a cut-away -> Layout -> "Pop-up card (you stay full-screen)".
