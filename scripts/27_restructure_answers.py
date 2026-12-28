#!/usr/bin/env python3
"""Restructure all 19 readymade interview answers into concise Situation/Task/Action/Result
form, grounded in the same real roles as before (ICICI Lombard, Max New York Life, Motif,
Galaxy BPM, Inspiretek, Iron Man Lifestyle). These are ILLUSTRATIVE STAR templates — the
prep UI shows a disclaimer telling the user to swap in their own real numbers/%/tools/methods.
Preserves {co}/{title} placeholders used at render time."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "interview_answers.json"

ANSWERS = {
"walk-me-through": """SITUATION: 21+ years running operations across insurance, travel & hospitality, banking, NBFC and recruitment staffing — not one sector.
TASK: Walk you through the arc and why this {title} role at {co} fits.
ACTION: Started 2005 at ICICI Lombard (12-person health-insurance sales team, Pune). ~5 years at Max New York Life — retention/collections across 30-40 Maharashtra & Goa branches. 2 years at Motif running MakeMyTrip domestic travel ops (~100 people). 8.5 years at Galaxy BPM (Ahmedabad/Kolkata) — headed sales ops, grew the BPO 150 to 600+ across US banking (Credit One), travel, digital marketing, loans, insurance. Since Jun 2024, Director of Operations at Inspiretek — 200+ BPO pros for US/UK, NBFC + recruitment staffing, with GenAI automation layered in.
RESULT: That cross-sector breadth is exactly why {co}'s {title} role feels like a natural next step.""",

"team-size": """SITUATION: Asked about the scale of teams I lead.
TASK: Give the real spans, current and past.
ACTION: Day-to-day now: 200+ BPO pros at Inspiretek (US/UK). At Galaxy the org I headed grew 150 to 600+ across two cities and five business lines (full org in the hundreds). At Max New York Life, indirect span over 30-40 branch offices. Preferred structure: a flat layer of team leads reporting to ops managers who report to me, with a dedicated quality + training lead alongside.
RESULT: Delivery and improvement run in parallel instead of fighting for the same people.""",

"turnaround": """SITUATION: Galaxy took on the Credit One US-banking process; the first 60 days were rough — wrong dialer setup, ~7% monthly attrition, missing the contact-rate SLA.
TASK: Right the ship without churning the team.
ACTION: Rebuilt the roster into smaller pods each with a dedicated team lead; fixed the US shift overlap; ran two weeks of focused refresher training on compliance + objection handling. Changed structure and tools first, not the people.
RESULT: Contact rate moved from the low-60s to the mid-80s in three months; attrition under 4%; client expanded scope ~30% that year.""",

"develop-leaders": """SITUATION: Four team leads at Galaxy were ready for more.
TASK: Grow them without losing their floor impact.
ACTION: Carved the operation into four verticals (banking, travel, digital marketing, loans) and made each a vertical head with their own P&L target. Put managers through formal programs — AMA Managerial Effectiveness + Leadership Development (which I'd done myself), and sponsored Six Sigma Green Belt for three people.
RESULT: Two became full operations managers within 18 months; the measure-before-fixing discipline stuck with the team.""",

"difficult-decision": """SITUATION: At Iron Man Lifestyle, I'd joined as Director of Operations to build a coaching + digital-content backend; within weeks the scope and commercial model weren't lining up.
TASK: Decide whether to keep pouring effort in.
ACTION: Sat with the founder, laid out the gap honestly, and we agreed to close it cleanly and hand over what we'd built — rather than drag it out burning money.
RESULT: Cost me a role short-term, but it was the right call for both sides. I went into Inspiretek two months later with a much sharper pre-signing checklist.""",

"slas": """SITUATION: Asked which SLAs I own day-to-day.
TASK: Give the current and past headline metrics.
ACTION: Now at Inspiretek: CSAT, first-contact resolution, AHT, schedule adherence, SLA compliance on ticket turnaround (US/UK). At Galaxy: contact rate, conversion, quality score for Credit One, plus revenue per associate across the travel + loan verticals. I'm a believer in visible dashboards — we put a live board on the floor at Galaxy.
RESULT: CSAT moved from ~78 to 89 over two quarters, partly because people could watch the number move in real time.""",

"scaling": """SITUATION: Galaxy scaled from 150 to 600+ associates and added a second delivery center in Kolkata.
TASK: Stand up the supporting functions for five verticals at once.
ACTION: Built a 30-day onboarding track so new hires were billable by week four; kept a ~8% floating bench to absorb client ramp-ups without burning the core team; stood up training, quality, HR and IT in parallel. Credit One volume alone went from ~40k to 120k+ calls/month at peak.
RESULT: Scaling held across headcount, process and volume without SLA slippage.""",

"workforce-planning": """SITUATION: Asked how I plan capacity.
TASK: Explain the method.
ACTION: Rolling 3-month forecast built from the client's historical volume, seasonality and attrition trends. At Galaxy the travel vertical spiked every Apr-May, so hiring started in February to build the bench before the curve hit. I track shrinkage (leave, training, attrition) at ~12-15% and plan to that, not the rosy number.
RESULT: I'd rather carry a small managed bench than miss an SLA and lose a client.""",

"process-reengineered": """SITUATION: At Max New York Life, retention was a mess of branch visits and paper chasing; persistency was slipping with nobody owning the at-risk policy list.
TASK: Fix the leak without a big headcount add.
ACTION: Pulled the data into one ranked list of lapsed + grace-period policies, assigned it to a small tele-collections team, and built a simple call cadence around it. This was my Six Sigma Green Belt project (Motorola training, 2010).
RESULT: Persistency on the targeted book rose ~8 percentage points in a year and we recovered a chunk of written-off premium. It taught me to measure the baseline before touching anything.""",

"pnl": """SITUATION: Asked about my P&L ownership.
TASK: Give the scope and the lever I worked hardest.
ACTION: At Galaxy: owned the operations P&L for the whole delivery center — two cities, 600+ people, five verticals; budget covered manpower, facility, IT and a training line. Hardest lever was revenue per associate — I pushed the mix toward higher-margin banking + loan processes while keeping cost per seat flat. At Inspiretek: the BPO ops cost center for 200+ heads, with targets on utilization + cost per transaction.
RESULT: Revenue per head up ~22% over three years with cost per seat flat.""",

"escalation": """SITUATION: At Galaxy, Credit One escalated twice — once when a dialer outage cost us a full night of calling, and once when a compliance finding came up on a recording.
TASK: Restore trust and the SLA fast.
ACTION: Dialer night — called the client lead within the hour, owned the miss, committed to a no-cost weekend makeup plan; we hit the weekly SLA by Sunday. Compliance finding — pulled the recording, ran focused retraining with the team involved, and put a quarterly audit in place so it didn't recur.
RESULT: Both times the client stayed and expanded. The rule I follow: call early, own it, and bring a plan — not just an apology.""",

"change-resistance": """SITUATION: At Galaxy I moved quality from end-of-call scoring to a coaching-led model; team leads pushed back hard, feeling they were losing control of their people's numbers.
TASK: Get adoption without a revolt.
ACTION: Kept the old score visible for one quarter as a parallel run, paired each lead with the quality coach, and showed them the coaching logs were actually moving their CSAT.
RESULT: After that quarter CSAT was up 6 points and the leads were the ones asking for more coaching time. Lesson: don't rip the old metric out on day one — leave the bridge up until people trust the new one.""",

"failure": """SITUATION: Iron Man Lifestyle — I took the Director of Operations role expecting to build a scalable coaching + content operation, and within weeks the unit economics didn't work for the volume we had.
TASK: Recognize it and recover.
ACTION: My mistake was keeping trying to fix it by adding scope instead of facing the commercial model.
RESULT: I walked away with a sharper due-diligence list — stress-test the commercial model in the first 30 days, not assume my job is just to execute — and it's served me well at Inspiretek.""",

"tight-timeline": """SITUATION: Inspiretek had to stand up a new US NBFC process in six weeks — dialer, CRM, hiring, training, compliance, the lot.
TASK: Go live on time without cutting corners on compliance.
ACTION: Ran it as a daily standup with the IT, HR and compliance leads; locked the process map in week one; hired in parallel against a fixed headcount target; ran training in two overlapping waves instead of sequencing things that could run at once.
RESULT: Went live on day 42 with the full team and hit the client's week-one SLA.""",

"conflicting-priorities": """SITUATION: At Galaxy, sales wanted a faster ramp for a new loan vertical and the bank client wanted zero compliance slippage — the two were in tension because faster ramp meant less training time.
TASK: Satisfy both without either side getting its way.
ACTION: Split it — a compressed two-week core-skills track to get people on the floor, then a structured four-week on-the-job coaching with a compliance buddy on the first 20 calls.
RESULT: Sales had headcount live in week three, and the bank had zero compliance findings in Q1. Both sides got their number.""",

"strategic-3years": """SITUATION: Asked where operations is heading over the next 3 years.
TASK: Give a view tied to {co}.
ACTION: Operations will split into two layers — the repeatable transactional work that AI handles, and the complex human-judgement work. For {co}, I'd push automation hard on the repeatable layer in year one (ticket routing, summary drafting, basic QA scoring) and reinvest the capacity into the judgement layer and into upskilling the team. I've been doing exactly this at Inspiretek with GenAI, and I'm finishing an AI tools program this year to stay current.
RESULT: The risk isn't the technology; it's moving the team along with it.""",

"first-90-days": """SITUATION: Asked for my 90-day plan.
TASK: Lay out the skeleton I've used before.
ACTION: First 30 — listen: sit with the team leads, read the last two quarters of SLA and CSAT data, talk to the top three clients. Next 30 — pick two or three quick wins, usually in schedule adherence or a stuck process, to show momentum. Last 30 — put the structure in place: the org chart, the dashboard cadence, and the development plan for the managers.
RESULT: I've used this skeleton at Inspiretek and at Galaxy before it; the quick wins matter because they buy you the credibility to make the bigger changes.""",

"ai-philosophy": """SITUATION: Asked about my philosophy on AI in operations.
TASK: Give a pragmatic stance with proof.
ACTION: AI should take the work that's repeatable and error-prone — first-level sorting, summary writing, QA flagging — and free the team to do the work that needs judgement and empathy. At Inspiretek we use GenAI for call summaries and initial QA scoring. I'm doing a Be10X AI tools workshop and an Outskill Generalist AI Mastermind this year, so I'm not learning this from a distance.
RESULT: After-call work cut by roughly a third. The philosophy is simple: automate the boring, elevate the human, and measure both.""",

"board-metrics": """SITUATION: Asked which five metrics I'd take to the board.
TASK: Pick a balanced set.
ACTION: (1) SLA compliance + CSAT as the delivery headline. (2) Cost per transaction + utilization as the efficiency story. (3) Revenue or contribution per associate. (4) Attrition + time-to-productivity as the people-health number. (5) A transformation metric — automation coverage or hours saved — to show we're moving the function forward, not just running it.
RESULT: Tie each one to a target and a trend, not just a snapshot, because boards trust direction more than a single number.""",
}

def main():
    old = json.loads(OUT.read_text())
    missing = [k for k in old if k not in ANSWERS]
    extra = [k for k in ANSWERS if k not in old]
    OUT.write_text(json.dumps(ANSWERS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(ANSWERS)} answers to {OUT}")
    if missing: print("WARN missing (not rewritten):", missing)
    if extra: print("WARN extra (new keys):", extra)
    # quick check: every answer has the 4 labels
    bad=[k for k,v in ANSWERS.items() if not all(L in v for L in ("SITUATION:","TASK:","ACTION:","RESULT:"))]
    print("answers missing a label:", bad or "none")
    print("avg chars:", sum(len(v) for v in ANSWERS.values())//len(ANSWERS))

if __name__ == "__main__":
    main()
