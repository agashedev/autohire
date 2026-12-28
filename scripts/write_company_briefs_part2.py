#!/usr/bin/env python3
"""Write company interview-prep briefs (part 2) as JSON."""
import json
from pathlib import Path
import os

OUT = str(Path(__file__).resolve().parent.parent / "data" / "company_briefs_part2.json")

briefs = [
    {
        "company": "Dutch",
        "culture": (
            "Not publicly available. No Indian customer-experience / contact-center company named "
            "'Dutch' (or 'Dutch.in' / 'Dutch Studio') could be confirmed via web search, AmbitionBox, "
            "Glassdoor, or LinkedIn; the domain dutch.in does not resolve (ENOTFOUND on 2026-11-23). "
            "Searches for 'Dutch customer experience India' and 'Dutch contact center India careers' "
            "return only Dutch-language customer-service roles and unrelated firms, so no employee-review "
            "data exists for this employer."
        ),
        "scope": (
            "Not publicly available. A CX / BPO employer called 'Dutch' operating in India could not be "
            "verified from public sources, so its size, India sites, and client base are unknown. The "
            "company identity should be treated as unconfirmed until the recruiter or candidate supplies "
            "the exact legal name and website."
        ),
        "recruitment_process": (
            "Not publicly available. No Glassdoor or AmbitionBox interview records exist for an Indian "
            "CX/BPO firm named 'Dutch', so round structure, assessments, and leadership/behavioral stages "
            "cannot be stated. Confirm the actual entity before briefing the candidate on process."
        ),
        "requirements": (
            "Not publicly available. Senior operations / service-delivery requirements for an employer "
            "matching this name are not documented in public job or review sources."
        ),
        "salary_structure": (
            "Not publicly available. No INR salary, variable-pay, bonus, or stock figures could be found "
            "for a company matching this name in India."
        ),
        "notable": (
            "The name 'Dutch' is ambiguous; it may refer to a small/niche CX startup with negligible "
            "public footprint, an informal brand, or a mis-recorded entity. Verify the exact legal name "
            "and website before relying on any brief; the suggested domains dutch.in / 'Dutch Studio' did "
            "not surface a matching Indian CX/contact-center company."
        ),
        "sources": [
            "https://dutch.in",
            "https://www.naukri.com/dutch-jobs-in-remote-india",
            "https://www.ambitionbox.com/reviews/the-dutch-door-reviews",
        ],
    },
    {
        "company": "AM InfoWeb",
        "culture": (
            "AM InfoWeb (AMI) is a healthcare-focused BPM employer that runs a 'Co-Managed Orchestrated "
            "Operations' model pairing AI with domain-trained teams rather than positioning itself as pure "
            "outsourcing. Glassdoor/AmbitionBox reviews exist but are moderate; the firm has been featured "
            "in Forbes India and SiliconIndia for health information management, signalling an established, "
            "domain-credentialed culture."
        ),
        "scope": (
            "AMI is a Business Process Management provider with 18+ years of experience and 2,000+ "
            "employees, touching ~3.1 million lives annually across healthcare, insurance, and legal "
            "verticals. Its services span Revenue Cycle Management (RCM), Release of Information (ROI), "
            "Record Retrieval & Litigation Support, Payer Support, and AI Contact Center Operations, "
            "delivered from its sole India center in Pune (Cerebrum IT Park, Kalyani Nagar) with a US "
            "presence (contact +1 347)."
        ),
        "recruitment_process": (
            "Glassdoor rates the AM InfoWeb interview experience 63.6% positive with a difficulty of "
            "2.64/5, and ~89% of candidates report interview-to-offer in under two weeks. The process "
            "typically involves HR screening, technical/assessment rounds, and one-on-one discussions; "
            "Team Lead tracks run 3-5 rounds (screening, technical assessments, one-on-ones)."
        ),
        "requirements": (
            "Senior ops / service-delivery roles expect strong healthcare-BPM domain knowledge (RCM, ROI, "
            "record retrieval) plus team and process leadership; Technical Lead postings cite 5-8 years in "
            "Pune, while Operations Management / client-servicing roles list 3+ years and broader account "
            "ownership. Managers should be comfortable with co-managed client engagement models."
        ),
        "salary_structure": (
            "AmbitionBox estimates Operations Management / client-servicing roles at ~INR 25.2L-36.3L/yr "
            "and a People Operations Manager in Pune at ~INR 15.9L/yr, while frontline Customer Service "
            "Executive roles range ~INR 2.8L-4.8L/yr by experience. Variable pay, bonus, and stock details "
            "for senior roles are not publicly disclosed."
        ),
        "notable": (
            "Pune (Cerebrum IT Park) is the only India delivery center; the firm markets a co-managed "
            "rather than pure-outsourcing model and carries Forbes India / SiliconIndia recognition in "
            "health information management."
        ),
        "sources": [
            "https://www.aminfoweb.com",
            "https://www.glassdoor.com/Interview/AM-InfoWeb-Interview-Questions-E985745.htm",
            "https://www.ambitionbox.com/overview/am-infoweb-overview",
            "https://in.linkedin.com/company/aminfoweb",
        ],
    },
    {
        "company": "Finkraft",
        "culture": (
            "Finkraft (FinKraft / Finkraft.ai) is a small AI-finance startup (~58 employees per Crustdata) "
            "built around 'Krafting reliable automated solutions', but employee sentiment is polarized: "
            "AmbitionBox rates it 2.5/5 (72 reviews) with work-life balance 2.4/5 and salary/benefits "
            "2.6/5, while some Glassdoor reviews praise supportive staff and innovative solutions. "
            "Bangalore employees rate compensation slightly higher at 3.0/5."
        ),
        "scope": (
            "Finkraft is an AI-driven finance platform for enterprise finance teams in the UAE and India, "
            "providing an integration/readiness layer for tax compliance, payables, and corporate spend "
            "across six modules (Compliance, Accounting Automation, Expense Management, Corporate Travel, "
            "ERP Integrations for SAP/Oracle/NetSuite/Tally, and AI Agents). Founded 2017 and HQ'd in "
            "Mahim, Mumbai with offices in Bengaluru (17th Cross Rd) and Dubai (DIFC), it serves 1,250+ "
            "enterprises across Travel, Manufacturing, Hospitality, Real Estate, Healthcare, and Tech, and "
            "reports recovering INR 300Cr+ while scaling from $1.5M to $10M ARR in 18 months."
        ),
        "recruitment_process": (
            "Glassdoor indicates the finance interview process usually has 2-3 rounds: an aptitude/"
            "technical test, a case-study or assignment on GST/compliance, and a managerial/HR round. "
            "AmbitionBox reports one experienced candidate went through 4 rounds (Resume Shortlist, "
            "One-on-one, Assignment), so senior ops/finance candidates should expect a GST/compliance case "
            "study plus leadership behaviorals."
        ),
        "requirements": (
            "Senior finance-operations roles (e.g., Finance Operations Manager, Bengaluru) expect 5-10 "
            "years in finance operations / accounting automation with GST/VAT compliance and ERP exposure; "
            "Program roles also list 5-10 years. The firm values fintech-compliance domain depth and the "
            "ability to scale operations during rapid ARR growth."
        ),
        "salary_structure": (
            "AmbitionBox estimates a Product Manager at ~INR 17.1L-18.9L/yr and market data pegs a Finance "
            "Operations Manager in Bangalore around INR 8.25L/yr at the low end and upward; the firm has "
            "raised only ~$120K (Crustdata), so equity may form part of senior compensation. Specific "
            "variable pay / bonus / stock figures for senior ops roles are not publicly disclosed."
        ),
        "notable": (
            "Holds ISO 27001/27017/27018, SOC 2 Type 2, PCI DSS Level 4 and GDPR certifications; claims "
            "1,250+ enterprise clients and INR 300Cr+ recovered, with a dual India presence (Mumbai HQ + "
            "Bengaluru) plus Dubai (DIFC)."
        ),
        "sources": [
            "https://finkraft.ai",
            "https://www.glassdoor.co.in/Interview/Finkraft-Interview-Questions-E8563280.htm",
            "https://www.ambitionbox.com/reviews/finkraft-reviews",
            "https://www.ambitionbox.com/interviews/finkraft-interview-questions",
        ],
    },
    {
        "company": "Entrata India",
        "culture": (
            "Entrata India is well-regarded: Glassdoor rates it 4.1/5 with 88% of employees recommending "
            "it, and AmbitionBox rates it 3.9/5 across 400+ reviews, with company culture the highest-"
            "rated factor (4.1) and career growth the lowest (3.1). Operations Manager reviewers "
            "specifically rate work-life balance 4.7/5, and overall work-life balance is 3.8/5."
        ),
        "scope": (
            "Entrata is a US-headquartered (Lehi, Utah) property-tech SaaS company (1,001-5,000 employees "
            "per LinkedIn) whose platform is an operating system for 'Autonomous Property Management' "
            "unifying leasing, payments, maintenance, renewals, and resident experience for multifamily, "
            "student, affordable, military, commercial, and manufactured-housing portfolios. Its India "
            "engineering/operations center is in Pune, and per its recent S-1 filing it had 233 customers "
            "with ARR exceeding $500K."
        ),
        "recruitment_process": (
            "AmbitionBox reports the interview-to-offer cycle typically takes under two weeks for 73% of "
            "candidates; a Director of Operations hire went through 3 rounds (Resume Shortlist, Assignment, "
            "HR), while experienced candidates face behavioral questions on operations-management fit and "
            "process optimization. Engineering roles add coding assessments, so senior ops candidates "
            "should expect an assignment plus leadership/behavioral and HR rounds."
        ),
        "requirements": (
            "Senior operations / service-delivery roles expect demonstrated operations-management and "
            "process-optimization experience (AmbitionBox lists Director of Operations and Operations "
            "Manager tracks) with leadership behaviorals on scaling delivery and metrics. The Pune center "
            "supports a global SaaS product, so cross-functional communication and SaaS-ops maturity are "
            "valued; director-level implies 10+ years."
        ),
        "salary_structure": (
            "AmbitionBox estimates an Operations Manager at Entrata India at roughly INR 81.9k-83.8k/month "
            "take-home (~INR 9.8L-10L/yr); broader Entrata salary reviews (50+ employees) exist but senior "
            "ops variable pay and stock are not fully public. As an S-1-stage US SaaS firm, equity/RSUs may "
            "supplement INR fixed pay for senior roles."
        ),
        "notable": (
            "Filed for IPO (S-1) around May 2026; India delivery is in Pune; the product spans OXP "
            "(operations) and RXP (resident experience) platforms with AI modules (Leasing AI, Maintenance "
            "AI, ELI Call Analysis) and serves 233 customers with ARR over $500K."
        ),
        "sources": [
            "https://www.entrata.com",
            "https://www.glassdoor.com/Overview/Working-at-Entrata-India-EI_IE520495.11,24.htm",
            "https://www.ambitionbox.com/reviews/entrata-india-reviews",
            "https://www.ambitionbox.com/interviews/entrata-india-interview-questions",
        ],
    },
]

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(briefs, f, ensure_ascii=False, indent=2)

# quick validation
with open(OUT, encoding="utf-8") as f:
    data = json.load(f)
assert len(data) == 4, f"expected 4 companies, got {len(data)}"
for d in data:
    for fld in ["company", "culture", "scope", "recruitment_process", "requirements",
                "salary_structure", "notable", "sources"]:
        assert fld in d, f"missing field {fld} in {d.get('company')}"
    assert isinstance(d["sources"], list) and 1 <= len(d["sources"]) <= 4
print(f"WROTE {OUT} with {len(data)} companies: {[d['company'] for d in data]}")
