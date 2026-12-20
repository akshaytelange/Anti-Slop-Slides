import json, html
pub = json.load(open(__import__('sys').argv[1] if len(__import__('sys').argv)>1 else 'marks.json'))
rows = [
("1","Q1","Separate DRAFT (open data gaps) from BLOCKED (production slips)","5","S"),
("2","Q2","Chart defaults: auto-sort, labels at bar end, light-grey context, one number format","4","S"),
("3","B1","Rewrite the SKILL.md agent loop: intake, analysis, critic, render review, stop rule","5","M"),
("4","Q3","Stable title band (the rule jumps on 9 of 26 slides)","3","S"),
("5","Q4","Builder bugs: 2x2 accent label, timeline not to scale, pill ovals, due-date wrap","3","S"),
("6","Q5","Examples and CSV path model the bar (no invented chart, weighted averages, target line, no jargon)","3","S"),
("7","B2","Lead-in line under the title and on-chart callouts","4","M"),
("8","B3","Auditor misses: unsorted bars, chart accent sprawl, split banners, dark slides, colour-word RAG, accent vs title, 'illustrative' data","4","M"),
("9","B4","Auditor false alarms: trackers, percent charts, box-only overlaps; score per slide","3","M"),
("10","B5","Critic: redundancy, evidence for the recommendation, no pressure to quantify without data","3","M"),
("11","Q6","Fix contradictions between SKILL.md, DECK.md, README, SETUP and the tells file","2","S"),
("12","Q7","Spec validation with plain errors; requirements file","2","S"),
("13","B6","One command (make) plus CI on Windows and macOS","3","M"),
("14","B7","New archetypes: Gantt, tracker, ghost deck, scatter, Marimekko, tornado, RACI, quote","4","L"),
("15","B8","Render-based geometry checks from the PDF","4","L"),
]
e=html.escape
out=[]
out.append("""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Anti-Slop-Slides review, Phase 1</title>
<style>body{font-family:Calibri,Carlito,Arial,sans-serif;max-width:1440px;margin:2rem auto;padding:0 1.5rem;color:#1E293B;line-height:1.45}
h1{font-size:28px;margin-bottom:.2rem}h2{font-size:21px;border-bottom:1px solid #CBD5E1;padding-bottom:.3rem;margin-top:2.4rem}
table{border-collapse:collapse;width:100%;font-size:15px}td,th{border-bottom:1px solid #E2E8F0;padding:.4rem .5rem;text-align:left;vertical-align:top}
th{color:#475569;font-weight:600}img{max-width:100%;border:1px solid #E2E8F0}figure{margin:1.6rem 0}figcaption{font-weight:600;margin:.4rem 0}
ol{margin-top:.3rem}.muted{color:#64748B;font-size:14px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:1rem}</style></head><body>
<h1>Anti-Slop-Slides: independent review, Phase 1</h1>
<p class="muted">Commit e12b664 · 20 December 2026 · all data synthetic · full text in REVIEW.md and SCORECARD.md</p>
<h2>Verdict</h2><ol>
<li>The visual floor is good: flat, white, one accent, sources everywhere.</li>
<li>The thinking is thin: the workflow never asks the agent to analyse (for example, the network rate after fixes).</li>
<li>The auditor's signal is inverted: honest v0 decks score 0 to 10 BLOCKED because each [DATA NEEDED] costs 15 points; outside AI decks score 76 to 91 READY.</li>
<li>Exhibits are correct but not crafted: unsorted, floating labels, dark context bars, no callouts, mixed formats.</li>
<li>The agent loop stops too early: no intake, no render review, no stop rule, critic never called.</li></ol>
<h2>v0 scorecard</h2><table><tr><th>Metric</th><th>v0</th></tr>
<tr><td>Red-pen comments per slide</td><td>2.47 (79 / 32)</td></tr>
<tr><td>Title-only read test</td><td>4 / 6 pass (briefs 2 and 3 fail)</td></tr>
<tr><td>Audit: READY decks, mean score</td><td>0 / 6, mean 4.5</td></tr>
<tr><td>Render defects</td><td>2 (brief 5, slide 4)</td></tr>
<tr><td>Math errors</td><td>0</td></tr>
<tr><td>Invented statistics, brief 5</td><td>0</td></tr>
<tr><td>Archetypes supported</td><td>5 full + 2 partial of 16</td></tr>
<tr><td>Agent steps brief to READY</td><td>READY not reachable; 6 manual steps, no loop</td></tr>
<tr><td>Tests</td><td>14 / 14 pass</td></tr></table>
<h2>Ranked opportunities (impact x effort)</h2><table><tr><th>#</th><th>ID</th><th>Opportunity</th><th>Impact</th><th>Effort</th></tr>""")
for r in rows: out.append("<tr>"+"".join(f"<td>{e(c)}</td>" for c in r)+"</tr>")
out.append("</table><p class='muted'>Quick wins: Q1 to Q7. Bigger bets: B1 to B8.</p><h2>Partner red-pen</h2>")
for d in pub:
    out.append(f"<figure><figcaption>{e(d['label'])}</figcaption><img src='{e(d['out'].replace('review/',''))}' alt='{e(d['label'])}'><ol>")
    out += [f"<li>{e(m['text'])}</li>" for m in d['marks']]
    out.append("</ol></figure>")
out.append("""<h3>ChatGPT baseline (local only)</h3><p class="muted">These two images live in the gitignored tests/corpus/private/ folder. They show only on a machine that has it. Comments are in that folder, not here.</p><div class="grid">
<img src="../tests/corpus/private/redpen/07_chatgpt_brief1_s3.png" alt="private" onerror="this.style.display='none'">
<img src="../tests/corpus/private/redpen/08_chatgpt_brief3_s5.png" alt="private" onerror="this.style.display='none'"></div>
<h2>v0 contact sheets</h2>""")
for n in ["brief1_late_orders","brief2_cost_reduction","brief3_market_entry","brief4_steerco","brief5_genai_consulting","brief6_analytics_roadmap","ex_q2_delivery","ex_showcase","ex_csv"]:
    out.append(f"<figure><figcaption>{n}</figcaption><img src='v0/renders/{n}_sheet.png' alt='{n}'></figure>")
out.append("<h2>Before / after</h2><p class='muted'>Filled in during Phase 2.</p></body></html>")
open('/home/user/Anti-Slop-Slides/review/index.html','w').write("\n".join(out))
