#!/usr/bin/env python3
"""Build company briefs JSON for interview-prep (senior ops / BPO / service-delivery, India)."""
import json
from pathlib import Path
import os

briefs = [
    {
        "company": "TaskUs",
        "culture": "TaskUs is rated 3.9/5 on Glassdoor (18,200+ reviews) with culture/values at 4.1 and work-life balance at 3.9, and markets a strong 'people-first', supportive vibe with perks like free meals and wellness time; AmbitionBox reviewers rate it lower at ~3.0/5. India reviews are mixed: many praise warm teammates and approachable leaders, while some Indore reviewers cite poor management, weak job security and limited growth.",
        "scope": "TaskUs is a US-headquartered multinational outsourcing/BPO firm focused on digital customer experience, content moderation, AI operations and risk services for high-growth tech companies. It runs delivery sites in India (notably Indore and the Delhi/NCR region) alongside sites in the Philippines, Malaysia, Taiwan and elsewhere, positioning itself as a 'different breed of BPO'. It serves clients shaping the future of the internet/economy and competes on tech-driven CX and AI services.",
        "recruitment_process": "Hiring typically moves through an application, recruiter/HR screen, an online assessment (often including a SpeechX communication/voice check) and/or aptitude and typing test, followed by in-depth hiring-manager discussions and a final interview. Glassdoor reports an overall ~14-day average cycle, with Operations Manager candidates describing 2-4 rounds (aptitude + one-on-one, sometimes a personality assessment); senior roles add leadership/behavioral depth.",
        "requirements": "Senior Operations Manager roles call for several years (typically 8+) of BPO/CX operations leadership, large-team people management, and metrics-driven delivery (SLA, CSAT, quality) experience. Domain exposure to content moderation, trust & safety, AI/data operations or digital CX is commonly sought, with strong communication and stakeholder management skills.",
        "salary_structure": "Per AmbitionBox (40 reports), a Senior Operations Manager at TaskUs in India earns roughly INR 19.8-22.6 lakhs per year, with an overall TaskUs India average near INR 22.3 lakhs (range INR 11.9-85.3 lakhs across profiles). Specific variable-pay/bonus/stock figures for these India ops roles were not publicly available; US equivalents run higher (~USD 97K-145K) but are not comparable to India pay.",
        "notable": "Self-styled 'different breed of BPO' built for high-growth tech clients; publicly listed (Nasdaq: TASK) and known for content moderation/trust & safety and AI-training work. India delivery footprint centred on Indore and Noida/Gurugram.",
        "sources": [
            "https://www.glassdoor.com/Reviews/TaskUs-Reviews-E350702.htm",
            "https://www.ambitionbox.com/salaries/taskus-salaries/senior-operations-manager",
            "https://www.glassdoor.com/Interview/TaskUs-Operations-Manager-Interview-Questions-EI_IE350702.0,6_KO7,25.htm",
            "https://www.taskus.com"
        ]
    },
    {
        "company": "WNS",
        "culture": "WNS is rated ~3.2/5 on Glassdoor (57% would recommend) and ~3.3/5 on AmbitionBox (17,000+ reviews), where salary/benefits score a low 2.9/5 and work culture ~3.1/5. Employees generally cite a stable, process-oriented BPM environment and decent work-life balance (Pune office ~3.2/5), but compensation is a recurring complaint.",
        "scope": "WNS is a global business process management (BPM) company - described as the first Indian pure-play BPM - with ~57,000-66,000 professionals across ~60-64 delivery centres serving 400-700+ clients across industries. It is headquartered/delivers heavily out of Pune, India, reported FY25 revenue of ~USD 1.31 billion, and spans analytics, research and industry-specific BPO across BFSI, travel, healthcare, retail/CPG and manufacturing.",
        "recruitment_process": "Operations Manager hiring is multi-round, commonly an HR screen followed by aptitude/communication and voice/skill assessments, then one or two one-on-one operations/manager rounds; AmbitionBox profiles show ~3 rounds (HR + two one-on-one). For senior/deputy-manager ops roles the flow is typically HR screen -> technical/assessment (aptitude, typing, essays/cases) -> manager/ops round.",
        "requirements": "Senior operations roles expect strong BPO/BPM delivery leadership, people management at scale, process governance (SLAs, quality, productivity), and client/stakeholder handling; domain depth in the vertical being hired for (e.g. BFSI, travel, healthcare) is valued. Group Manager-level pricing/analytics roles ask for 8+ years of relevant BPO experience and RFI/RFP/commercial exposure.",
        "salary_structure": "Per AmbitionBox, a Senior Group Operations Manager at WNS India earns ~INR 26.5-36.3 lakhs/year, while an Operations Manager is ~INR 12.4-14.8 lakhs; Glassdoor lists a Senior Operations Manager average near INR 19.2 lakhs and 6figr shows Senior Group Manager ranges of INR 21-42 lakhs. Specific variable-pay/bonus/stock splits for these roles were not separately disclosed in public sources.",
        "notable": "Claims to be the first Indian pure-play BPM company; NYSE-listed (WNS) with deep Pune delivery roots and a strong analytics/digital-transformation positioning.",
        "sources": [
            "https://www.ambitionbox.com/reviews/wns-reviews",
            "https://www.ambitionbox.com/salaries/wns-salaries/senior-group-operations-manager",
            "https://www.glassdoor.co.in/Salary/Wns-Global-Services-Senior-Operations-Manager-Salaries-E6141773_D_KO20,45.htm",
            "https://www.wns.com/about-us/history"
        ]
    },
    {
        "company": "Accenture (in India)",
        "culture": "Accenture is rated 3.7/5 on Glassdoor (185,000+ reviews; 3.7 culture/values, 3.6 work-life) and ~3.7/5 on AmbitionBox (82,000+ reviews), often described as a 'global family' with friendly coworkers and exposure to large marquee clients. The flip side is a heavy matrix structure, process/bureaucracy and burnout in some teams; an AmbitionBox 'Operations' sub-rating was very low (1.9/5) but on a tiny sample of 9 reviewers.",
        "scope": "Accenture is a global professional-services giant with ~814,000 employees worldwide (FY2026) and ~699,000 in India, ~USD 74 billion FY2026 revenue, serving 9,000+ clients across 120+ countries. Its Operations & Delivery (BPO/BPS, managed services) practice is a major business line in India with large delivery centres (e.g. Bengaluru) handling BPO across finance, HR, procurement, customer and industry operations.",
        "recruitment_process": "Senior Manager hiring typically runs ~4 rounds over 4-6 weeks: an HR/recruiter screen, a technical/skill interview, a behavioral/managerial round, and a final senior-leadership/strategic-discussion round. Glassdoor notes Senior Operations Manager candidates see a structured flow starting with an online assessment followed by technical and HR interviews; expect a blend of role-knowledge, judgment, culture-fit and past-experience (behavioral) questions.",
        "requirements": "Senior Manager service-delivery roles commonly require 12-15+ years (some postings 16-25 years) of operations/service-delivery experience, with skills in business process design, operations management, business-case development and SLA governance. Domain depth (HR service delivery, finance & accounting, customer operations, etc.) and large-team/people leadership are expected.",
        "salary_structure": "Per AmbitionBox, a Senior Manager (Service & Operations) at Accenture India earns ~INR 49.2-54.4 lakhs/year; 6figr lists an average of ~INR 34.3 lakhs (range INR 29.7-80.3 lakhs) for Senior Manager. Accenture India pay typically includes a fixed component plus variable/performance bonus, but role-specific variable and stock splits were not separately disclosed in public sources.",
        "notable": "Among the largest employers in India (~699,000 people); Operations/BPO is a core practice with a long Bengaluru delivery heritage and 25+ years of BPO experience supporting 45+ languages.",
        "sources": [
            "https://www.ambitionbox.com/salaries/accenture-salaries/senior-manager",
            "https://www.ambitionbox.com/reviews/accenture-reviews",
            "https://newsroom.accenture.com/fact-sheet",
            "https://www.accenture.com/us-en/careers/explore-careers/area-of-interest/operations-delivery-careers"
        ]
    },
    {
        "company": "Paytm",
        "culture": "Paytm is rated ~3.2/5 on Glassdoor (5,700+ reviews) but work-life balance and culture/values score only 2.7, with ~43% willing to recommend; AmbitionBox rates it ~3.0/5 (10,300+ reviews). Reviews describe a fast-paced, startup-like, ambition-driven culture, but also frequent long hours, working weekends and burnout; some ex-employees call it the worst culture they have experienced.",
        "scope": "Paytm is an Indian multinational fintech company headquartered in Noida, specialising in digital payments and financial services (payments, payments-bank-adjacent services, merchant services, and financial-services distribution/credit). It is a household-name consumer brand with a large merchant network; it recently swung to profit (reported ~INR 225 Cr Q2 FY27 net profit, ~28% YoY revenue growth) after restructuring following RBI action on Paytm Payments Bank.",
        "recruitment_process": "Operations Manager hiring is reported as ~3-5 rounds over 4-6 weeks: resume shortlist, initial screening, technical round, leadership interaction, and a final decision-making round, per Dataford and AmbitionBox one-on-one profiles. Difficulty is rated moderate; senior roles emphasise leadership/behavioral fit and candidate-company/product fit alongside operational depth.",
        "requirements": "Senior operations roles typically require strong operations management and scaling experience in a fintech/payments or high-growth tech environment, with skills in process design, metrics/analytics, vendor or partner operations and large-team leadership. Domain exposure to payments, merchant onboarding, risk/fraud or financial-services operations is commonly sought.",
        "salary_structure": "Pay Weekday data, a Senior Manager at Paytm earns ~INR 14-25 LPA (median ~INR 18 LPA, 56 salaries), while a Paytm Payments Services Operations Manager nets roughly INR 92.5-94.6k/month (~INR 11 LPA) per AmbitionBox; general India Sr. Operations Manager pay averages ~INR 17.3 LPA. Paytm (as a listed startup) offers ESOPs/stock in many roles, but role-specific variable-pay and ESOP detail for senior ops was not publicly broken out.",
        "notable": "Pioneer of Indian digital payments and a household brand; recent strategic pivot to profitability after the 2024 RBI restrictions on Paytm Payments Bank, with a renewed focus on core payments and financial-services distribution.",
        "sources": [
            "https://www.ambitionbox.com/reviews/paytm-reviews",
            "https://www.glassdoor.com/Reviews/Paytm-Reviews-E1159356.htm",
            "https://dataford.io/interview-guides/paytm/operations-manager",
            "https://www.reuters.com/technology/indias-paytm-posts-narrower-sequential-loss-before-one-offs-payments-business-2025-01-20"
        ]
    }
]

out_path = str(Path(__file__).resolve().parent.parent / "data" / "company_briefs_part1.json")
os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(briefs, f, ensure_ascii=False, indent=2)

# Verify by reloading
with open(out_path, encoding="utf-8") as f:
    reloaded = json.load(f)
print("Wrote", out_path)
print("Companies:", [b["company"] for b in reloaded])
print("Count:", len(reloaded))
for b in reloaded:
    assert all(k in b for k in ["company","culture","scope","recruitment_process","requirements","salary_structure","notable","sources"]), b["company"]
    assert len(b["sources"]) >= 2, b["company"]
print("Validation OK: all 4 objects have required fields and 2+ sources.")
