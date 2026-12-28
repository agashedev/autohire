"""Facts shown on every job card (v7.5.64): salary, experience required, work mode. Plain text extraction, no AI."""
import re

_ND = re.compile(r"not\s+disclosed|undisclosed|competitive|as per industry|negotiable|best in industry|n/?a\b", re.I)
_INR = re.compile(r"(?:₹|\binr\b|\brs\.?)\s*([\d][\d,]*(?:\.\d+)?)\s*(?:-|–|—|to)\s*(?:₹|\binr\b|\brs\.?)?\s*([\d][\d,]*(?:\.\d+)?)\s*(lpa|l\.?p\.?a\.?|lacs?|lakhs?|cr|crores?|k)?", re.I)
_LPA = re.compile(r"\b(\d{1,3}(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d{1,3}(?:\.\d+)?)\s*(lpa|l\.?p\.?a\.?|lacs?(?:\s*p\.?a\.?)?|lakhs?(?:\s*p\.?a\.?)?)\b", re.I)
_FX = re.compile(r"([$£€])\s?([\d][\d,]*(?:\.\d+)?)\s*(k)?\s*(?:-|–|—|to)\s*(?:[$£€])?\s?([\d][\d,]*(?:\.\d+)?)\s*(k)?", re.I)
_EXP_RANGE = re.compile(r"\b(\d{1,2})\s*(?:-|–|—|to)\s*(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b", re.I)
_EXP_MIN = re.compile(r"\b(\d{1,2})\s*\+\s*(?:years?|yrs?)\b|\b(?:minimum|at least|min\.?)\s*(?:of\s*)?(\d{1,2})\s*(?:years?|yrs?)\b|\b(\d{1,2})\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)\b", re.I)

def _lpa(v: float, unit: str, raw: str) -> float | None:
    u = (unit or "").lower()
    if u.startswith("cr"): return v * 100
    if u in ("lpa", "l.p.a", "l.p.a.") or u.startswith("lac") or u.startswith("lakh"): return v
    n = float(str(raw).replace(",", ""))
    return n / 100000 if n >= 100000 else None

def _fmt_inr(lo: float, hi: float) -> str:
    f = lambda x: (f"{x:.0f}" if abs(x - round(x)) < 0.05 else f"{x:.1f}")
    return f"₹{f(lo)}–{f(hi)} LPA" if hi != lo else f"₹{f(lo)} LPA"

def salary_from_item(item: dict) -> str:
    """Structured salary fields that job APIs return (Adzuna, JSearch, Himalayas, Naukri via SearchApi, Google Jobs…)."""
    if not isinstance(item, dict): return ""
    def num(*keys):
        for k in keys:
            v = item.get(k)
            if isinstance(v, (int, float)) and v > 0: return float(v)
        return None
    s = item.get("salary")
    if isinstance(s, dict): s = s.get("text") or s.get("range") or ""
    s = s or (item.get("detected_extensions") or {}).get("salary") if isinstance(item.get("detected_extensions"), dict) or s else s
    if isinstance(s, str) and s.strip() and not _ND.search(s): return _clean_text(s)
    lo, hi = num("salary_min", "minSalary", "job_min_salary", "min_salary"), num("salary_max", "maxSalary", "job_max_salary", "max_salary")
    if lo or hi:
        cur = str(item.get("currency") or item.get("job_salary_currency") or item.get("salary_currency") or "").upper(); per = str(item.get("job_salary_period") or "").upper()
        lo = lo or hi; hi = hi or lo
        if per in ("MONTH", "MONTHLY"): lo, hi = lo * 12, hi * 12
        if cur in ("INR", "") and max(lo, hi) >= 100000 and (cur == "INR" or "adzuna" in str(item.get("redirect_url", "")).lower() or max(lo, hi) >= 300000):
            return _fmt_inr(lo / 100000, hi / 100000)
        sym = {"USD": "$", "GBP": "£", "EUR": "€", "INR": "₹"}.get(cur, (cur + " ") if cur else "")
        k = lambda v: f"{v/1000:.0f}k" if v >= 10000 else f"{v:.0f}"
        return f"{sym}{k(lo)}–{sym}{k(hi)}" if hi != lo else f"{sym}{k(lo)}"
    return ""

def _clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()[:40]

def salary_from_text(text: str) -> str:
    t = str(text or "")
    if not t: return ""
    m = _LPA.search(t)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        if 0 < lo <= hi <= 500: return _fmt_inr(lo, hi)
    m = _INR.search(t)
    if m:
        unit = m.group(3) or ""
        lo, hi = _lpa(float(m.group(1).replace(",", "")), unit, m.group(1)), _lpa(float(m.group(2).replace(",", "")), unit, m.group(2))
        if lo and hi and 0 < lo <= hi <= 1000: return _fmt_inr(lo, hi)
    m = _FX.search(t)
    if m:
        sym = m.group(1); lo = float(m.group(2).replace(",", "")) * (1000 if m.group(3) else 1); hi = float(m.group(4).replace(",", "")) * (1000 if m.group(5) else 1)
        if lo < 1000 and not m.group(3) and not m.group(5): return ""            # '$5 - 10' is not a salary
        if lo <= hi: return f"{sym}{lo/1000:.0f}k–{sym}{hi/1000:.0f}k"
    return ""

def experience_from_text(text: str) -> str:
    t = str(text or "")
    m = _EXP_RANGE.search(t)
    if m and int(m.group(1)) < int(m.group(2)) <= 40: return f"{m.group(1)}–{m.group(2)} yrs"
    m = _EXP_MIN.search(t)
    if m:
        n = next((g for g in m.groups() if g), None)
        if n and 0 < int(n) <= 40: return f"{n}+ yrs"
    return ""

def work_mode(job: dict, text: str = "") -> str:
    try:
        from location_pref import classify
        c = classify(job.get("location", ""), job.get("title", ""), job.get("snippet", "") or text)
        if c["remote"]: return "Remote"
    except Exception: pass
    head = " ".join([str(job.get("location", "")), str(job.get("title", "")), str(text)[:300]]).lower()
    if "hybrid" in head: return "Hybrid"
    if re.search(r"\b(remote|work from home|wfh|work from anywhere)\b", head): return "Remote"
    return "On-site"

def extract(job: dict, text: str = "") -> dict:
    body = " ".join([str(job.get("snippet", "")), str(text or "")])
    sal = job.get("salary") or salary_from_text(body)
    return {"salary": sal if sal and not _ND.search(str(sal)) else "", "experience": experience_from_text(body), "workMode": work_mode(job, text)}
