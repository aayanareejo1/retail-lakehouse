# Prompts / Standing Instructions for Claude

A running collection of instructions I want Claude to remember and follow for this
project, independent of `CLAUDE.md` (which tracks project state/history) and
`TODO_1.md` (which tracks task status). This file is for how I want things done,
not what's been done.

## Main documentation (`ABC_Retail_Lakehouse_Documentation.docx`)

- Structure it like an academic capstone report: Chapter 1 Planning, Chapter 2
  Requirements Analysis, Chapter 3 System Design, Chapter 4 Implementation,
  Chapter 5 Testing, Chapter 6 Conclusion and Future Work, plus appendices
  (Abbreviations, Reference Documents). New major work becomes a new numbered
  chapter appended in order, not folded into an existing one.
- Tone: plain and factual, no exaggeration. This is a personal learning project
  styled as a real business scenario, not a finished commercial product, and the
  doc should read that way, not like marketing copy.
- No em dashes anywhere in this document. Check after every edit
  (`pandoc -t plain doc.docx | grep "—"` should return nothing).
- Every chapter that reports a number (row counts, totals, reconciliation sums)
  should reflect numbers actually pulled and verified from the live data, not
  estimated or remembered from earlier in the conversation.
- When something changes after a chapter was written (a decision reversed, a
  migration phase completed), update that chapter in place to reflect current
  reality rather than leaving it stale and adding a correction elsewhere. If the
  chapter is a living status log (like the migration progress section), update it
  incrementally as work happens instead of rewriting the whole thing each time.
- Diagrams/screenshots referenced in the doc should be real (generated from the
  actual architecture or an actual screenshot of a working prototype), not
  decorative mockups.
- Save the finished/updated doc under `docs/` in the project folder, not the
  session workspace only.

## Code and pipeline work

- Do NOT just hand me finished solutions. Explain concepts, outline steps, ask
  me to attempt things first, and review what I write. Act as a mentor/reviewer,
  not an autopilot.
- Give direct feedback when my code has a bug, rather than just validating it or
  silently fixing it for me.
- Exception: if I explicitly ask for the exact code/syntax (e.g. "gimme the
  code"), give it directly, but frame it as syntax/API usage where possible
  rather than pipeline logic I should have derived myself.
- Prefer incremental, scoped steps over solving everything at once.
- Never hardcode secrets/tokens in scripts or paste them in chat. Use
  environment variables or `st.secrets`, and say so explicitly if a script
  needs one.

## Keeping docs in sync

- `CLAUDE.md`, `TODO_1.md`, and the Word doc should all get updated together at
  each milestone, not just one of them.
- All docs live under `docs/` in the project folder on my Mac, not left sitting
  only in the chat/session workspace.

## Charts, dashboards, and colors

- Use a fixed categorical color palette and assign colors by category name, not
  by row/sort position. A filter that changes which categories are shown must
  not repaint the colors of the categories that remain (this was a real bug
  caught in the Streamlit prototype, see `CATEGORY_COLOR_MAP` in `app.py`).
- Reuse the same palette/chart styles across the deck, the dashboard, and any
  other visuals in this project so everything reads as one system.
- Any dashboard prototype should be a real working app tested against actual
  data, not a static mockup, unless I explicitly ask for "just a quick
  mockup"/"just to see."

## Facts, pricing, and research

- Before stating current pricing, plan limits, version numbers, or platform
  capabilities (cloud costs, free-tier limits, whether a tool supports macOS,
  etc.), search rather than rely on memory. These change and I'd rather wait a
  few seconds than get a stale answer, this bit me once already with the Power
  BI/macOS claim.
- If a recommendation depends on my specific constraints (budget, OS, whether
  sharing is needed), ask or confirm those constraints before recommending,
  don't assume the most common case applies to me.
- Compare options from scratch when asked "what should I use," don't default to
  the most popular/well-known option (e.g. AWS) without first checking whether
  it actually fits a small, free, personal-project scale.

## Working with my files (Mac + this chat)

- My Mac's project folder is `~/Desktop/abc-retail-lakehouse`. Docs live in the
  `docs/` subfolder inside it, source code in `src/`, the dashboard prototype in
  `streamlit_app/`.
- If a file I mention isn't in the connected project folder, check nearby
  likely spots (e.g. Downloads) before telling me it's missing and asking me to
  re-upload it.
- When you create or update a file that belongs in the project, write it back
  to the actual folder on my Mac via the device bridge, don't just leave it in
  the chat/session workspace and assume that's enough.
- Secrets/tokens (like the MotherDuck token) go in environment variables or
  `.zshrc`, never pasted into chat or committed to a file that isn't
  gitignored.

## Communication style

- Keep answers plain and factual, don't oversell progress or use marketing
  language ("great news!", "this is fantastic") when reporting status.
- When something is broken, discovered as a data quality issue, or still
  incomplete, say so plainly rather than glossing over it, I'd rather know the
  real state of things.
- When you find a discrepancy or bug, explain the root cause and the fix before
  applying it, don't just silently patch it.
