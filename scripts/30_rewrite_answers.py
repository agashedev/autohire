"""Rewrite the 19 seeded interview answers from SITUATION/TASK/ACTION/RESULT labelled
blocks into flowing first-person, human-voice answers — as if the assistant is the
candidate preparing for the interview, with concrete numbers the user swaps.

Keeps the {title}/{co} placeholders and the real sample numbers; only the format
and voice change. Writes data/interview_answers.json in place.
"""
import json
from pathlib import Path

ANSWERS = {
    "walk-me-through": (
        "Twenty-one years running operations, but not in one lane — insurance, travel and "
        "hospitality, banking, NBFC, and recruitment staffing. I started in 2005 at ICICI Lombard, "
        "running a 12-person health-insurance sales team in Pune. About five years at Max New York "
        "Life followed, handling retention and collections across 30-40 branches in Maharashtra and "
        "Goa. Then two years at Motif running MakeMyTrip's domestic travel operations, roughly a "
        "hundred people. The longest stretch was eight and a half years at Galaxy BPM in Ahmedabad "
        "and Kolkata — I headed sales ops and grew the BPO from 150 to 600-plus across US banking "
        "for Credit One, travel, digital marketing, loans and insurance. Since June 2024 I've been "
        "Director of Operations at Inspiretek, leading 200-plus BPO professionals supporting US and "
        "UK clients across NBFC and recruitment staffing, with GenAI automation layered in. That "
        "cross-sector breadth is exactly why the {title} role at {co} feels like a natural next step for me."
    ),
    "team-size": (
        "Right now, day to day, I lead 200-plus BPO professionals at Inspiretek across US and UK "
        "operations. Before that, at Galaxy, the organization I headed grew from 150 to 600-plus "
        "across two cities and five business lines — the full org ran into the hundreds. Earlier at "
        "Max New York Life I had indirect span over 30-40 branch offices. The structure I prefer is a "
        "flat layer of team leads reporting to operations managers who report to me, with a dedicated "
        "quality and training lead alongside. That way delivery and improvement run in parallel "
        "instead of fighting for the same people."
    ),
    "turnaround": (
        "At Galaxy we took on the Credit One US-banking process, and the first 60 days were rough — "
        "wrong dialer setup, attrition around 7 percent a month, and we were missing the contact-rate "
        "SLA. Rather than churn the team, I rebuilt the roster into smaller pods each with a dedicated "
        "team lead, fixed the US shift overlap, and ran two weeks of focused refresher training on "
        "compliance and objection handling. I changed the structure and the tools first, not the "
        "people. Contact rate moved from the low-60s to the mid-80s in three months, attrition "
        "dropped under 4 percent, and the client expanded scope about 30 percent that year."
    ),
    "develop-leaders": (
        "I had four team leads at Galaxy who were ready for more, and I didn't want to lose their "
        "floor impact while growing them. So I carved the operation into four verticals — banking, "
        "travel, digital marketing and loans — and made each of them a vertical head with their own "
        "P&L target. I put the managers through formal programs: AMA Managerial Effectiveness and "
        "Leadership Development, which I'd done myself, and I sponsored Six Sigma Green Belt for "
        "three of them. Two became full operations managers within 18 months, and the "
        "measure-before-fixing discipline stuck with the whole team."
    ),
    "difficult-decision": (
        "At Iron Man Lifestyle I'd joined as Director of Operations to build a coaching and "
        "digital-content backend, and within weeks the scope and the commercial model weren't lining "
        "up. I had to decide whether to keep pouring effort in. I sat with the founder, laid out the "
        "gap honestly, and we agreed to close it cleanly and hand over what we'd built rather than "
        "drag it out burning money. It cost me a role short-term, but it was the right call for both "
        "sides — and I went into Inspiretek two months later with a much sharper pre-signing checklist."
    ),
    "slas": (
        "Day to day at Inspiretek I own CSAT, first-contact resolution, AHT, schedule adherence, and "
        "SLA compliance on ticket turnaround for US and UK. At Galaxy it was contact rate, conversion "
        "and quality score for Credit One, plus revenue per associate across the travel and loan "
        "verticals. I'm a believer in visible dashboards — we put a live board on the floor at "
        "Galaxy, and CSAT moved from about 78 to 89 over two quarters, partly because people could "
        "watch the number move in real time."
    ),
    "scaling": (
        "At Galaxy we scaled from 150 to 600-plus associates and added a second delivery center in "
        "Kolkata, which meant standing up the supporting functions for five verticals at once. I "
        "built a 30-day onboarding track so new hires were billable by week four, kept an 8-percent "
        "floating bench to absorb client ramp-ups without burning the core team, and stood up "
        "training, quality, HR and IT in parallel. Credit One volume alone went from about 40,000 to "
        "120,000-plus calls a month at peak. Scaling held across headcount, process and volume "
        "without SLA slippage."
    ),
    "workforce-planning": (
        "I plan capacity on a rolling three-month forecast built from the client's historical volume, "
        "seasonality and attrition trends. At Galaxy the travel vertical spiked every April-May, so "
        "hiring started in February to build the bench before the curve hit. I track shrinkage — "
        "leave, training, attrition — at around 12-15 percent and plan to that, not the rosy number. "
        "I'd rather carry a small managed bench than miss an SLA and lose a client."
    ),
    "process-reengineered": (
        "At Max New York Life, retention was a mess of branch visits and paper chasing, and "
        "persistency was slipping with nobody owning the at-risk policy list. I had to fix the leak "
        "without a big headcount add. I pulled the data into one ranked list of lapsed and "
        "grace-period policies, assigned it to a small tele-collections team, and built a simple call "
        "cadence around it — this was my Six Sigma Green Belt project, Motorola training, 2010. "
        "Persistency on the targeted book rose about 8 percentage points in a year and we recovered a "
        "chunk of written-off premium. It taught me to measure the baseline before touching anything."
    ),
    "pnl": (
        "At Galaxy I owned the operations P&L for the whole delivery center — two cities, 600-plus "
        "people, five verticals; the budget covered manpower, facility, IT and a training line. The "
        "hardest lever was revenue per associate, so I pushed the mix toward higher-margin banking "
        "and loan processes while keeping cost per seat flat. At Inspiretek it's the BPO ops cost "
        "center for 200-plus heads, with targets on utilization and cost per transaction. Revenue per "
        "head was up about 22 percent over three years with cost per seat flat."
    ),
    "escalation": (
        "At Galaxy, Credit One escalated twice — once when a dialer outage cost us a full night of "
        "calling, and once when a compliance finding came up on a recording. The dialer night, I "
        "called the client lead within the hour, owned the miss, and committed to a no-cost weekend "
        "makeup plan; we hit the weekly SLA by Sunday. On the compliance finding, I pulled the "
        "recording, ran focused retraining with the team involved, and put a quarterly audit in "
        "place so it didn't recur. Both times the client stayed and expanded. The rule I follow is "
        "simple: call early, own it, and bring a plan — not just an apology."
    ),
    "change-resistance": (
        "At Galaxy I moved quality from end-of-call scoring to a coaching-led model, and the team "
        "leads pushed back hard — they felt they were losing control of their people's numbers. "
        "Rather than force it through, I kept the old score visible for one quarter as a parallel "
        "run, paired each lead with the quality coach, and showed them the coaching logs were "
        "actually moving their CSAT. After that quarter CSAT was up 6 points and the leads were the "
        "ones asking for more coaching time. The lesson: don't rip the old metric out on day one — "
        "leave the bridge up until people trust the new one."
    ),
    "failure": (
        "At Iron Man Lifestyle I took the Director of Operations role expecting to build a scalable "
        "coaching and content operation, and within weeks the unit economics didn't work for the "
        "volume we had. My mistake was keeping trying to fix it by adding scope instead of facing the "
        "commercial model. I walked away with a sharper due-diligence list — stress-test the "
        "commercial model in the first 30 days, don't assume my job is just to execute — and it's "
        "served me well at Inspiretek."
    ),
    "tight-timeline": (
        "Inspiretek had to stand up a new US NBFC process in six weeks — dialer, CRM, hiring, "
        "training, compliance, the lot. I ran it as a daily standup with the IT, HR and compliance "
        "leads, locked the process map in week one, hired in parallel against a fixed headcount "
        "target, and ran training in two overlapping waves instead of sequencing things that could "
        "run at once. We went live on day 42 with the full team and hit the client's week-one SLA."
    ),
    "conflicting-priorities": (
        "At Galaxy, sales wanted a faster ramp for a new loan vertical and the bank client wanted "
        "zero compliance slippage, and the two were in tension because faster ramp meant less "
        "training time. I split it — a compressed two-week core-skills track to get people on the "
        "floor, then a structured four-week on-the-job coaching with a compliance buddy on the first "
        "20 calls. Sales had headcount live in week three, and the bank had zero compliance findings "
        "in Q1. Both sides got their number."
    ),
    "strategic-3years": (
        "Over the next three years I see operations splitting into two layers — the repeatable "
        "transactional work that AI handles, and the complex human-judgement work. For {co}, I'd "
        "push automation hard on the repeatable layer in year one — ticket routing, summary "
        "drafting, basic QA scoring — and reinvest the capacity into the judgement layer and into "
        "upskilling the team. I've been doing exactly this at Inspiretek with GenAI, and I'm "
        "finishing an AI tools program this year to stay current. The real risk isn't the "
        "technology; it's moving the team along with it."
    ),
    "first-90-days": (
        "My 90-day plan follows a skeleton I've used before. First 30 days I listen — sit with the "
        "team leads, read the last two quarters of SLA and CSAT data, talk to the top three clients. "
        "The next 30 I pick two or three quick wins, usually in schedule adherence or a stuck "
        "process, to show momentum. The last 30 I put the structure in place — the org chart, the "
        "dashboard cadence, and the development plan for the managers. I've used this at Inspiretek "
        "and at Galaxy before it; the quick wins matter because they buy you the credibility to make "
        "the bigger changes."
    ),
    "ai-philosophy": (
        "My philosophy on AI in operations is pragmatic: it should take the work that's repeatable "
        "and error-prone — first-level sorting, summary writing, QA flagging — and free the team to "
        "do the work that needs judgement and empathy. At Inspiretek we use GenAI for call summaries "
        "and initial QA scoring, and after-call work dropped by roughly a third. I'm doing a Be10X "
        "AI tools workshop and an Outskill Generalist AI Mastermind this year, so I'm not learning "
        "this from a distance. The philosophy is simple: automate the boring, elevate the human, and "
        "measure both."
    ),
    "board-metrics": (
        "If I take five metrics to the board, I'd pick a balanced set. First, SLA compliance and CSAT "
        "as the delivery headline. Second, cost per transaction and utilization as the efficiency "
        "story. Third, revenue or contribution per associate. Fourth, attrition and "
        "time-to-productivity as the people-health number. And fifth, a transformation metric — "
        "automation coverage or hours saved — to show we're moving the function forward, not just "
        "running it. I tie each one to a target and a trend, not just a snapshot, because boards "
        "trust direction more than a single number."
    ),
}

p = Path("data/interview_answers.json")
orig = json.loads(p.read_text())
# sanity: same keys, no STAR labels
assert set(ANSWERS) == set(orig), f"key mismatch: {set(ANSWERS) ^ set(orig)}"
for k, v in ANSWERS.items():
    assert "SITUATION" not in v and "TASK:" not in v and "ACTION:" not in v and "RESULT:" not in v, k
p.write_text(json.dumps(ANSWERS, ensure_ascii=False, indent=2))
print(f"rewrote {len(ANSWERS)} answers; no STAR labels; placeholders kept where the answer references the role/company")
