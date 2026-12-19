# The 31 AI Slide Tells (Full Reference)

Source: Analyst Academy — *Remove the AI slop from your decks* (Paul Moss, Nov 2026), comparing ~100 AI slides across 17 tools against 100 real consulting, bank, and research slides.

> This catalog is an independent summary written for this project. It is not affiliated with or endorsed by Analyst Academy. The percentages are quoted from their published analysis; read the original for full context.

---

## Strong Signal (Top 5 Diagnostic Tells — 80% AI vs 21% Real)

| # | Tell | AI vs Real | Fix |
|---|------|-----------|-----|
| **19** | Anything above the title (ALL-CAPS eyebrow, kicker, breadcrumb, pill) | 46% vs 8% | Start the slide with the title. No eyebrow. If a template requires section markers, keep them small, sentence case, fixed spot. |
| **12** | Same-shape sentences (colon titles, em-dash pivots) | 40% vs 19% | Write short, active sentences you would say in a meeting. Vary sentence length. |
| **29** | Production slips (overlap, overflow, placeholders, split words, math mismatch) | 30% vs 7% | Inspect every slide at full size. Remove placeholders (`xxx`, `[Detail]`, `Series 1`). Verify title numbers match charts. |
| **30** | Takeaway box or bottom banner (`Key takeaway`, `So what`, `Bottom line`) | 18% vs 3% | Put the takeaway in the title. If a secondary note is needed, write plain text in the body with no box, fill, or label. |
| **31** | Full-height colored edge strip | 17% vs 1% | Leave slide edges alone. Margins frame the content. |

---

## Some Signal (Smaller Gap — Fix Early)

| # | Tell | AI vs Real | Fix |
|---|------|-----------|-----|
| **17** | Groups of three by habit (adjectives, bullets) | 21% vs 11% | Use as many items as the content needs. Cut filler items. |
| **4** | Buzzword phrasing (`unlock`, `elevate`, `delve`, `leverage`, etc.) | 15% vs 8% | Specific nouns and plain verbs. Name the team, number, date, and place. |
| **9** | Centered everything | 6% vs 0% | Left-align body text. Center only a single big number, short quote, or section break. |
| **13** | Inflated significance (`pivotal`, `testament to`, `crucial role`, `broader trend`) | 3% vs 0% | State what happened and how big it was. |

---

## Weak Signal (Still Worth Fixing for Consulting Quality)

| # | Tell | Fix |
|---|------|-----|
| **1** | Generic label titles (`Overview`, `Key Insights`, `Next Steps`) | Full-sentence takeaway titles that form an argument when read in sequence. |
| **2** | Emoji bullets and icons in circles | Drop decorative icons. Use space for real charts, screenshots, or whitespace. |
| **3** | Purple glow gradients and glassmorphism | Flat fills. Restrained palette: white background, charcoal text, muted gray, one accent. |
| **5** | Symmetric three-icon grid | Asymmetric layouts that follow the content. |
| **6** | Stock 3D blobs and generic hero images | Show the real subject or use no image at all. |
| **7** | Uniform bullet walls (5–7 same-length bold-lead bullets) | One idea per slide. Vary rhythm (quiet, dense, quiet). |
| **8** | Fake stats / numbers without visible source | Real data only. Every number needs a named source; else `[DATA NEEDED: ...]`. |
| **11** | Chart junk and decorative diagrams | Takeaway title, minimal gridlines, gray for context, accent for the point, annotation on what to notice. |
| **14** | Vague attributions (`experts say`, `studies show`, `many believe`) | Name the person/report/dataset and date, or cut the claim. |
| **16** | `"It's not just X, it's Y"` / `"Not only X, but Y"` | Delete the first half and state Y plainly. |
| **18** | Rounded boxes with colored left/top accent stripe | Delete the box. Use whitespace, alignment, or a thin gray rule. |
| **20** | Short thick accent bar above/under title | Let title size, weight, and position lead (keep a thin house rule only if flat and consistent). |
| **22** | Everything the same weight | One dominant element per slide; clearly larger title; demote everything else. |
| **23** | Default type / mixed sizes & flourish words | One typeface, regular + bold only, 3–4 consistent sizes. Never bold AND color the same word for emphasis. |
| **24** | Floating cards and drop shadows | Completely flat. Zero drop shadows, no cards in cards. |
| **25** | Accent color everywhere | Accent *only* on the one thing that matters on that slide. |
| **26** | Default palettes (cream+terracotta, dark navy+neon) | Choose palette on purpose and lock it. |
| **27** | Pills, badges, status dots | Write the plain word in text or table cell. |
| **28** | Dashboard stat tiles (row of 4–6 equal KPI boxes) | Show the one proving number large or in a chart; put the rest in a table. |

---

## Not Measured (Deck-Level Rules)

| # | Tell | Fix |
|---|------|-----|
| **10** | Same layout on every slide | Rotate a small set of layouts based on content. |
| **15** | Tidy `"Challenges and Future Prospects"` ending | End on the decision or ask (who does what by when). |
| **21** | Full-sentence subtitle on title slide | Short metadata (audience, meeting, date) or omit. |

---

## Banned Words & Phrases

`unlock`, `elevate`, `delve`, `dive in`, `leverage`, `empower`, `harness`, `seamless`, `robust`, `game-changer`, `cutting-edge`, `transformative`, `synergy`, `journey` (unless literal travel), `"in today's fast-paced world"`, `"let's explore"`, `"pivotal"`, `"a testament to"`, `"plays a crucial role"`, `"marks a shift"`, `"broader trend"`, `"experts say"`, `"studies show"`, `"many believe"`, `"it's not just"`, `"not only"`

---

## Swapping to Your Firm's Branding Later

When switching from Neutral Corporate Slate (`#0F4C81`) to your firm's reference decks:
- A strong brand color (for example a vivid violet) is fine **when used flat and sparingly**: white background, black or dark gray text, and the brand color only on the key data point.
- Keep **zero** glow gradients, **zero** drop shadows, and **zero** frosted glass cards.
- Update only the `PALETTE` dict inside `scripts/build_starter_deck.py` once you have sample decks to match.
