#!/usr/bin/env bash
# Edit the clips in drop-in-order/ with Claude.
# From a Terminal: starts Claude so you can watch and chat.
# From the app icon (no Terminal): Claude edits in the background and the studio
# opens in your browser, showing progress until the reel is ready.
cd "$(dirname "$0")"
[ -f .venv/bin/activate ] && source .venv/bin/activate
export PATH="$HOME/.local/bin:/usr/bin:$PATH"

if [ -t 1 ] && [ -z "$ONETAKE_NO_BROWSER" ]; then
  exec claude "I have a new reel to edit"
fi

PORT=$(python3 -c "from engine import config; print(config.settings()['port'])")
URL="$(python3 -c "from engine import config; print(config.studio_url())" 2>/dev/null || echo "http://localhost:$PORT/")#newreel"
STATUS=projects/.newreel.json
LOG=projects/.newreel.log

# make sure the studio is running
if ! python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:$PORT/api/status', timeout=1)" 2>/dev/null; then
  nohup python3 -m engine open --no-browser > projects/.studio.log 2>&1 &
  sleep 3
fi

if [ -z "$(ls -A drop-in-order | grep -v '^\.keep$')" ]; then
  echo "{\"status\": \"noclips\", \"started\": $(date +%s)}" > "$STATUS"
  [ -z "$ONETAKE_NO_BROWSER" ] && bash ./open-url.sh "$URL"
  exit 0
fi

if [ -z "$ONETAKE_NO_BROWSER" ] && [ -f "$STATUS" ] && grep -q '"running"' "$STATUS"; then  # already editing: just show it
  bash ./open-url.sh "$URL"
  exit 0
fi

AUTO=false; [ -n "$ONETAKE_AUTO_RENDER" ] && AUTO=true
echo "{\"status\": \"running\", \"started\": $(date +%s), \"step\": \"start\", \"step_at\": $(date +%s), \"auto_render\": $AUTO, \"pid\": $$}" > "$STATUS"
[ -z "$ONETAKE_NO_BROWSER" ] && bash ./open-url.sh "$URL" &

# 1. Import it here (joining, transcribing, rough cut) so it never depends on Claude waiting for it
if ! python3 -m engine new > "$LOG" 2>&1; then
  echo "{\"status\": \"failed\", \"ended\": $(date +%s)}" > "$STATUS"
  exit 1
fi
NAME=$(python3 -c "from engine import project; print(project.list_projects()[0]['name'])")

# 2. Claude reviews the cut and styles it, plus the extra versions (an hour at most)
PROMPT="Project $NAME is ALREADY imported (joined, transcribed, rough-cut and lip-sync checked). Do NOT run 'new' and
do NOT look in drop-in-order/ (it is empty on purpose). Start at step 3 of CLAUDE.md with 'show $NAME' (review the cut),
then run 'learned' (what the user changed in past edits: follow those patterns), and do the styling pass (step 4) in the
user's DEFAULT style: lookbook/STYLE.md section '★★★ DEFAULT ... like my TSMC reel' (its full edit is in
lookbook/references/tsmc-reel/project.json): cinematic-pill captions, a new visual every 3-5 s that literally shows the words (mostly POP-UP cards
where I stay full-screen, "layout": "popup"; split screens only for big numbers/rules/charts, never more than two in a row), a CAPS hook with a (bracketed) line, bold CAPS labels with one blue accent word, logos on
company names, money and lists popping on their words, equation panels for rules, a specific CTA, soft music, no filter.
B-roll must literally show the words: pick with 'broll-index' (what clips really show, never the filename), check every
new clip with broll-check and describe it with broll-describe. If the import log says the VOICE BANK HIT 30 MINUTES,
start your summary with that news. Make ONE version only: don't run 'variants'.
You're running in the background from One Take: the studio is already running, so don't open it, and there's
nobody to answer questions, so make sensible choices yourself. Run every command in the foreground and wait
for it to finish; never start anything in the background. Finish with the short summary for the user
(what you cut and styled)."
# fast mode (the default): a quicker Claude model and a lean pass; "edit_speed": "best" in settings.json for the full one
MODEL=()
if python3 -c "from engine import config; import sys; sys.exit(0 if config.fast() else 1)"; then
  MODEL=(--model sonnet)
  PROMPT="$PROMPT

Fast mode: the user wants this quick. Make every edit you need, but work efficiently: read lookbook/STYLE.md and
'show' once, combine changes, check at most one still, and only download B-roll if a moment clearly needs it.
Still fix every misheard word (finance terms, names, numbers): captions must be right."
fi
RESULT=done
printf "\n\n" >> "$LOG"  # Claude's summary starts a new paragraph (the studio shows the last one)
if command -v claude >/dev/null 2>&1 && CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 timeout 60m claude -p "$PROMPT" "${MODEL[@]}" \
     --permission-mode acceptEdits \
     --allowedTools "Bash(python3 -m engine:*)" "Bash(ls:*)" Read Write Edit Glob Grep >> "$LOG" 2>&1; then
  :
else
  # Claude unavailable (not installed, usage limit, stuck…): finish the automatic styling without Claude
  for V in $(python3 -c "from engine import variants; print(' '.join(variants.family('$NAME')))"); do
    python3 -m engine sfx-auto "$V" >> "$LOG" 2>&1
    python3 -m engine edge-check "$V" --fix >> "$LOG" 2>&1
  done
  printf "\n\n" >> "$LOG"
  echo "Claude couldn't style this one, so One Take made the automatic cut, captions, hook and sounds. Open it to review, or use Ask Claude to style it further." >> "$LOG"
fi
# phone uploads: render it and put the MP4 in Google Drive "One Take/Ready"
if [ "$RESULT" = done ] && [ -n "$ONETAKE_AUTO_RENDER" ]; then
  for V in $(python3 -c "from engine import variants; print(' '.join(variants.family('$NAME')))"); do
    python3 -c "from engine import inbox; inbox.deliver('$V')" >> "$LOG" 2>&1 || RESULT=failed
  done
fi
python3 -c "from engine import progress; progress.finish('$RESULT')" > projects/.newreel.times 2>&1 \
  || echo "{\"status\": \"$RESULT\", \"ended\": $(date +%s)}" > "$STATUS"
