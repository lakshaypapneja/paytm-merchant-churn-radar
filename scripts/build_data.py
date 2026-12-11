#!/usr/bin/env python3
"""
Builds data/dashboard_data.json solely from data/raw_reviews.json
(our scraper's 2,000-review cap per app, aligned to the exact same common window).

Guardrails enforced:
  1. Same common date window across all three apps (intersection of raw windows).
  2. Mutually exclusive primary theme classification for every review.
  3. 15-review minimum floor on combined theme totals.
  4. Verbatim Indian Rupee (INR) extraction ONLY for merchant-reported held,
     disputed, or debited amounts (excluding non-INR currencies such as taka,
     monthly turnover, loan offers, and promo Rs 1 promises).
  5. Bidirectional switching table with raw counts AND per-1,000-reviews rates.
  6. Zero data outside the common 3,765-review window.
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

RAW_PATH = DATA_DIR / "raw_reviews.json"
OUT_PATH = DATA_DIR / "dashboard_data.json"

MIN_THEME_FLOOR = 15

THEME_DEFS = [
    ("soundbox", "Soundbox billing & device deactivation"),
    ("settlement", "Settlement holds & frozen accounts"),
    ("support", "Field agent & support"),
    ("app_qr", "App & QR failures"),
    ("loan", "Loan & repayment"),
    ("pricing", "Pricing & charges"),
    ("switching", "Named competitor & exit mentions"),
    ("positive", "Positive"),
    ("general_unspecific", "General / unspecific complaint or neutral"),
]

# ---------- Pattern definitions (English + Hinglish + Devanagari) ----------

RE_SWITCHING_ACTION = re.compile(
    r"\b(switch(?:ing)?|shift(?:ing)?|mov(?:e|ing)\s+to|going\s+back\s+to|better\s+to\s+opt|opt\s+for|go\s+for|use\s+alternative|alternative\s+merchant|discontinue|uninstall(?:ed|ing)?|delet(?:e|ed|ing)\s+(?:this\s+)?app|clos(?:e|ed|ing)\s+(?:my\s+)?account|band\s+kar|chhod|chhor|better\s+than|se\s+acch?a|से\s+अच्छा|पेक्षा.*बरे|is\s+better|best\s+service\s+for|use\s+bharat|use\s+phone|use\s+paytm)\b",
    re.I,
)

RE_SOUNDBOX = re.compile(
    r"\b(sound\s*box|soundbox|smart\s*speaker|speaker|audio\s*box|voice\s*box|deactivat|cancel(?:lation)?\s+(?:of\s+)?(?:my\s+)?(?:sound|speaker|box)|pick\s*up\s+(?:sound|speaker|box)|return(?:ed)?\s+(?:the\s+)?(?:sound|speaker|box)|pos\s*machine|card\s*machine|swipe\s*machine|edc)\b|साउंड\s*बॉक्स|साउंडबॉक्स|स्पीकर|साउंड\s*स्पीकर|बॉक्स",
    re.I,
)

RE_SETTLEMENT = re.compile(
    r"\b(settle(?:ment|d)?|sattlment|hold|held|on\s*hold|holding|frozen|freez(?:e|ed|ing)|block(?:ed)?\s+(?:my\s+)?(?:account|merchant|payment|amount|transfer)|suspend(?:ed)?|pending\s+(?:payment|settlement|amount)|not\s+(?:credited|received|settled)|credit(?:ed)?\s+to\s+(?:my\s+)?bank|stuck|struck|fasa|fansa|fs\s+gya|fas\s+gaya|ruka\s+ke|reverse\s+kar|withdraw(?:al)?|bank\s+transfer\s+(?:is\s+)?block|120\s*days|180\s*din|90\s*days)\b|सेटलमेंट|फंसा|फसा|ब्लॉक|होल्ड",
    re.I,
)

RE_LOAN = re.compile(
    r"\b(loan|emi|edi|repay(?:ment)?|cibil|credit\s+limit|borrow|interest\s+rate|foreclos|overdue|bounce\s+charge|collection\s+agent|harass(?:ment|ing)?)\b|लोन|किस्त|ईएमआई",
    re.I,
)

RE_PRICING = re.compile(
    r"\b(charge(?:s|d|ing)?|deduct(?:ed|ion|ing)?|rent(?:al)?|fee(?:s)?|mdr|hidden\s+charge|extra\s+charge|loot|extortion|auto[\s-]?debit|kat\s*(?:liya|raha|rahe|gaya|te)|kaat\s*(?:liya|raha)|paise?\s+kat|paisa\s+kat|paisa\s+cut|cut\s+liya|cutting\s+money|rupee|rs\.?|₹|refund)\b|चार्ज|किराया|काट\s*लिया|कट\s*रहा|रुपये|रुपए|पैसे\s*कट|रिफंड",
    re.I,
)

RE_SUPPORT = re.compile(
    r"\b(customer\s*(?:care|support|service)|support\s*team|help\s*desk|helpline|call\s*center|toll[\s-]?free|agent|executive|field\s*(?:staff|agent|boy|executive)|representative|no\s*response|not\s*responding|no\s*one\s*(?:respond|pick|call|listen)|ticket|complaint|chat\s*bot|chatbot|kyc|verification|document(?:s)?\s*reject|cpv|onboard)\b|कस्टमर\s*केयर|सपोर्ट|एजेंट|शिकायत|जवाब\s*नहीं|सुनवाई|सुनता\s*नहीं",
    re.I,
)

RE_APP_QR = re.compile(
    r"\b(qr\s*code|\bqr\b|scan(?:ner|ning)?|login|log\s*in|logout|log\s*out|otp|crash(?:es|ing)?|bug|glitch|update|loading|not\s*(?:open|work)(?:ing)?|server\s*down|network|slow|hang(?:s|ing)?|error|technical\s*(?:problem|issue)|notification|alert|history|report|statement|staff\s*(?:view|member|account)|multi\s*device|switch\s*shop|sub[\s-]?user|profile\s*update|bank\s*add|add\s*bank|upi\s*id|payment\s*link|voice\s*alert|sound\s*not\s*coming)\b|लॉगिन|लॉगआउट|बैंक\s*ऐड|अपडेट|स्कैनर|नोटिफिकेशन",
    re.I,
)

RE_POS_TEXT = re.compile(
    r"\b(good|great|best|nice|awesome|excellent|super|superb|love|helpful|useful|easy|fast|smooth|happy|satisfied|wonderful|fantastic|perfect|amazing|thank|thanks|ok|okay|fine|mast|badiya|badhiya|accha|achha|acha|shandar|zabardast|bahut\s*accha)\b|अच्छा|बढ़िया|मस्त|धन्यवाद|शुक्रिया|सुपर",
    re.I,
)

COMP_CANONICAL = [
    ("Paytm", re.compile(r"\bpaytm\b|पेटीएम", re.I)),
    ("PhonePe", re.compile(r"\bphone\s*pe\b|\bphone\s*pay\b|फोन\s*पे", re.I)),
    ("BharatPe", re.compile(r"\bbharat\s*pe\b|\bbharat\s*pay\b|\bbharath\s*pay\b|भारत\s*पे", re.I)),
    ("Google Pay", re.compile(r"\bgoogle\s*pay\b|\bg\s*pay\b|\bgpay\b|गूगल\s*पे", re.I)),
    ("Pine Labs", re.compile(r"\bpine\s*labs?\b", re.I)),
    ("Razorpay", re.compile(r"\brazorpay\b", re.I)),
]

APP_KEY_TO_CANON = {
    "paytm": "Paytm",
    "phonepe": "PhonePe",
    "bharatpe": "BharatPe",
}

CANON_TO_APP_KEY = {v: k for k, v in APP_KEY_TO_CANON.items()}


def find_competitors_mentioned(text: str, self_key: str) -> list[str]:
    self_name = APP_KEY_TO_CANON[self_key]
    found = []
    for name, rx in COMP_CANONICAL:
        if name == self_name:
            continue
        if rx.search(text):
            found.append(name)
    return found


def classify_review(r: dict, app_key: str) -> str:
    """Assign exactly ONE primary theme to each review."""
    score = r["score"]
    txt = r["content"] or ""
    low = txt.lower().strip()

    if score >= 4:
        return "positive"

    if score == 3 and RE_POS_TEXT.search(txt) and not (
        RE_SOUNDBOX.search(txt)
        or RE_SETTLEMENT.search(txt)
        or RE_LOAN.search(txt)
        or RE_PRICING.search(txt)
        or RE_SUPPORT.search(txt)
        or RE_APP_QR.search(txt)
    ):
        return "positive"

    is_ui_switch_shop = bool(re.search(r"switch\s+(?:shop|account)\b", low))
    has_other_comp = bool(find_competitors_mentioned(txt, app_key))
    if not is_ui_switch_shop and (
        (has_other_comp and RE_SWITCHING_ACTION.search(txt))
        or re.search(
            r"\b(uninstall(?:ed|ing)?|delet(?:e|ed|ing)\s+(?:this\s+)?app|clos(?:e|ed|ing)\s+(?:my\s+)?(?:merchant\s+)?account|discontinue\s+(?:this\s+)?(?:soundbox|service|app)|going\s+back\s+to|shifting\s+to|switching\s+to|switch\s+to\s+(?:a\s+)?free|never\s+use\s+again|stopped\s+using|leaving\s+(?:paytm|phonepe|bharatpe))\b",
            low,
        )
    ):
        return "switching"

    if RE_SOUNDBOX.search(txt):
        return "soundbox"
    if RE_SETTLEMENT.search(txt):
        return "settlement"
    if RE_LOAN.search(txt):
        return "loan"
    if RE_PRICING.search(txt):
        return "pricing"
    if RE_SUPPORT.search(txt):
        return "support"
    if RE_APP_QR.search(txt):
        return "app_qr"

    return "general_unspecific"


def detect_named_switching(r: dict, app_key: str) -> list[str]:
    if r["score"] > 2:
        return []
    txt = r["content"] or ""
    low = txt.lower()
    comps = find_competitors_mentioned(txt, app_key)
    if not comps:
        return []

    if "PhonePe" in comps and re.search(r"\bphone\s+per\b", low) and not re.search(r"\bphone\s*pe\b|\bphone\s*pay\b|फोन\s*पे", txt, re.I):
        comps = [c for c in comps if c != "PhonePe"]
    if not comps:
        return []

    if re.search(r"just\s+like\s+phonepe|i\s+like\s+bharatpe|phone\s*pay\s*ki\s*trah|paytm\s+keeps\s+unilaterally", low):
        return []

    switch_cue = re.search(
        r"(going\s+back\s+to|shifting\s+to|switch(?:ing)?\s+to|better\s+to\s+opt|u\s+can\s+go\s+for|go\s+for|use\s+(?:bharat|phone|paytm|google|gpay)|used\s+alternative|is\s+better|much\s+better\s+than|best\s+service\s+for|vo\s+best\s+he|bharat\s*pay\s*best|isase\s+achcha|पेक्षा.*बरे)",
        txt,
        re.I,
    )
    if not switch_cue:
        return []
    return comps


def extract_disputed_amounts(r: dict) -> list[dict]:
    """
    Extract merchant-reported Indian Rupee (INR) amounts held, disputed, or debited.
    Excludes non-INR currencies (e.g. taka), monthly turnover, loan offers, and promo Rs 1 promises.
    """
    if r["score"] > 3:
        return []
    txt = r["content"] or ""
    low = txt.lower()

    # Exclude non-INR currency reviews (e.g. Bangladeshi taka) and feature requests
    if re.search(r"\btaka\b", low) or "ex. rs200" in low or "please update to speaker box" in low:
        return []

    if re.search(r"\b(fasa|fansa|fs\s+gya|ruka\s+ke|stuck|struck|hold|held|holding|pending|not\s+credited|not\s+received|aya\s+hi\s+nahi|settle\s+nahin|balance)\b", low):
        default_kind = "held"
    elif re.search(r"\b(deduct|deducting|cut|cutting|kat|kaat|charge|charged|charges|debit|paid|baught|bought|rent|rental|lekr|काट|कट|काढून)\b", low):
        default_kind = "debited"
    else:
        default_kind = "disputed"

    patterns = [
        (re.compile(r"(₹\s*([0-9][0-9,]*(?:\.[0-9]+)?))", re.I), False),
        (re.compile(r"(\b(?:rs\.?|inr|rupees?)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\b)", re.I), False),
        (re.compile(r"(\b([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:rs\.?|rupees?|rupey|rupya|rupaye|ru\b|/-|रुपए|रुपये|रुपया|₹))", re.I), False),
        (re.compile(r"(\b([0-9][0-9,]*(?:\.[0-9]+)?)\s*k\b)", re.I), True),
        # Context-bound bare INR numbers directly adjacent to hold/debit/settlement/charge verbs
        (
            re.compile(
                r"((?:mera|meri|my|amount|cut|kat|deducted|deducting|cutting\s+money|charge|charged|charges|swipe|speaker\s+with)\s+([0-9][0-9,]{1,6})(?:\s+(?:fasa|rs|got\s+stuck|amount|aya|cut|kat|liya|charge|ka\s+sattlment|ki\s+payment|per\s+month))?)",
                re.I,
            ),
            False,
        ),
        (
            re.compile(
                r"(\b([0-9][0-9,]{1,6})\s+(?:fasa\s+hua|got\s+stuck|amount\s+aya|amount\s+on\s+holding|ka\s+sattlment|ki\s+payment\s+ruka|lekr\s+dakar|cut\s+liya|charge\s+thisukuntaru|ru\s+kat))",
                re.I,
            ),
            False,
        ),
    ]

    candidates = []
    for pat, is_k in patterns:
        for m in pat.finditer(txt):
            lit = m.group(1).strip()
            num_str = m.group(2).replace(",", "")
            try:
                val = float(num_str)
            except ValueError:
                continue
            if is_k:
                val *= 1000
            candidates.append((m.start(), m.end(), lit, val))

    candidates.sort(key=lambda x: x[0])

    results = []
    seen_vals = set()

    for start, end, lit, val in candidates:
        if val < 2 or val in (2024, 2025, 2026):
            continue
        window_before = txt[max(0, start - 28):start].lower()
        window_after = txt[end:min(len(txt), end + 28)].lower()
        tight_ctx = window_before[-18:] + " " + lit.lower() + " " + window_after[:18]
        local_ctx = window_before + " " + lit.lower() + " " + window_after

        # Exclude promo/threshold/turnover/loan-offer/broker/date contexts
        if re.search(
            r"\b(lakh|lack|broker|one\s+time\s+payment\s+of\s+rupees\s+99|agreed\s+as\s+rupees\s+24|over\s+20k|receive\s+payments\s+over|20\s+hazar\s+payment\s+lo|soundbox\s+for\s+just|only\s+1\s*rs|1\s*rs\s+rent|999\s+wala\s+lifetime|displayed\s+in\s+application\s+49|my\s+loan\s+150000\s+approved)\b",
            local_ctx,
        ):
            continue
        if not re.search(r"(₹|rs|inr|rupee|rupey|rupya|rupaye|ru\b|/-|रुपए|रुपये|रुपया|k\b)", lit, re.I):
            if re.search(r"^\s*(days?|din|months?|mahine|years?|sal|hrs?|hours?|minutes?|times?|nov|november|dec|december|oct|october)\b", window_after):
                continue
        if not re.search(
            r"(₹|rs\.?|inr|rupee|rupey|rupya|rupaye|/-|रुपए|रुपये|रुपया|fasa|stuck|struck|fs\s+gya|ruka\s+ke|holding|cut|cutting|kat|kaat|deduct|charge|charges|paid|baught|refund|amount|balance|settle|sattlment|loot|debit|katega|maar\s+liye|lost\s+money|lekr\s+dakar|काट|कट|काढून)",
            local_ctx,
            re.I,
        ):
            continue
        # Specific de-duplication / noise exclusions
        if val in (399, 299) and "कुल ₹698" in txt:
            continue
        if val == 24 and "agreed as rupees 24" in low:
            continue
        if val == 49 and ("btate hai 49" in low or "displayed in application 49" in low):
            continue
        if val == 18 and "gst" in local_ctx:
            continue
        if val == 2400 and "2400 ki vajah se" in low:
            continue
        if val in (129, 139) and "now ₹149" in low:
            continue
        if val in (5, 7, 10, 20, 30) and not re.search(r"(₹|rs|rupee|/-)", lit, re.I):
            continue
        # Exclude "9000 ke payment mein dedh sau rupaye" (9000 is transaction size, not fee)
        if val == 9000 and "dedh sau" in low:
            continue

        kind = default_kind
        if re.search(r"(deduct|deducting|cut|cutting|kat|kaat|charge|charged|charges|debit|paid|baught|rent|rental|loot|lekr\s+dakar|3rs\s+for\s+manual|charged\s+3\s+rupees|काट|कट|काढून)", tight_ctx, re.I):
            kind = "debited"
        elif re.search(r"(fasa|fansa|fs\s+gya|ruka\s+ke|stuck|struck|hold|held|holding|pending|not\s+credited|aya\s+hi\s+nahi|balance|settle|sattlment|maar\s+liye)", local_ctx, re.I):
            kind = "held"
        elif re.search(r"(deduct|deducting|cut|cutting|kat|kaat|charge|charged|charges|debit|paid|rent|rental|loot|काट|कट|काढून)", local_ctx, re.I):
            kind = "debited"

        if val not in seen_vals:
            seen_vals.add(val)
            results.append(
                {
                    "amount": round(val, 2) if val % 1 else int(val),
                    "literal": lit,
                    "kind": kind,
                }
            )

    return results


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0
    k = (len(sorted_vals) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def main():
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))

    raw_mins = [raw["apps"][k]["rawMinDate"] for k in ["paytm", "phonepe", "bharatpe"]]
    raw_maxs = [raw["apps"][k]["rawMaxDate"] for k in ["paytm", "phonepe", "bharatpe"]]
    common_start = max(raw_mins)
    common_end = min(raw_maxs)

    print(f"Common window across all 3 apps: {common_start} to {common_end}")

    app_summaries = {}
    all_window_reviews = []
    theme_totals = Counter()
    theme_by_app = {k: Counter() for k in ["paytm", "phonepe", "bharatpe"]}

    money_records = []
    switching_records = []

    for app_key in ["paytm", "phonepe", "bharatpe"]:
        app_obj = raw["apps"][app_key]
        window_revs = [
            r for r in app_obj["reviews"]
            if r.get("date") and common_start <= r["date"] <= common_end
        ]
        window_revs.sort(key=lambda x: x["at"], reverse=True)

        star_counts = Counter(r["score"] for r in window_revs)
        n = len(window_revs)
        avg_r = round(sum(r["score"] for r in window_revs) / n, 2) if n else 0
        low_n = sum(1 for r in window_revs if r["score"] <= 2)
        one_n = star_counts[1]

        for r in window_revs:
            theme = classify_review(r, app_key)
            theme_totals[theme] += 1
            theme_by_app[app_key][theme] += 1

            amounts = extract_disputed_amounts(r)
            switch_targets = detect_named_switching(r, app_key)

            rec = {
                "id": r["id"],
                "app": app_key,
                "appName": app_obj["name"],
                "date": r["date"],
                "score": r["score"],
                "user": r["user"],
                "content": r["content"],
                "theme": theme,
                "amounts": amounts,
                "switchTargets": switch_targets,
                "hasReply": bool(r.get("reply")),
            }
            all_window_reviews.append(rec)

            if amounts:
                for a in amounts:
                    assert a["literal"] in r["content"], f"Literal {a['literal']} not in {r['id']}"
                money_records.append(rec)

            if switch_targets:
                switching_records.append(rec)

        app_summaries[app_key] = {
            "key": app_key,
            "name": app_obj["name"],
            "storeTitle": app_obj["storeTitle"],
            "developer": app_obj["developer"],
            "package": app_obj["package"],
            "storeUrl": app_obj["storeUrl"],
            "storeScore": app_obj["storeScore"],
            "storeRatings": app_obj["storeRatings"],
            "installs": app_obj["installs"],
            "retrievedCount": app_obj["retrievedCount"],
            "reachedCap2000": app_obj["retrievedCount"] >= 2000,
            "rawMinDate": app_obj["rawMinDate"],
            "rawMaxDate": app_obj["rawMaxDate"],
            "windowCount": n,
            "windowStart": common_start,
            "windowEnd": common_end,
            "windowAvgRating": avg_r,
            "lowStarCount": low_n,
            "lowStarSharePct": round(low_n / n * 100, 1) if n else 0,
            "oneStarCount": one_n,
            "oneStarSharePct": round(one_n / n * 100, 1) if n else 0,
            "starCounts": {str(s): star_counts[s] for s in [1, 2, 3, 4, 5]},
        }

    # Themes (15-review floor applies to combined totals)
    themes_output = []
    suppressed_themes = []
    for tid, label in THEME_DEFS:
        tot = theme_totals[tid]
        per_app = {}
        for k in ["paytm", "phonepe", "bharatpe"]:
            c = theme_by_app[k][tid]
            n = app_summaries[k]["windowCount"]
            per_app[k] = {
                "count": c,
                "sharePct": round(c / n * 100, 2) if n else 0,
            }
        entry = {
            "id": tid,
            "label": label,
            "totalCount": tot,
            "meetsFloor": tot >= MIN_THEME_FLOOR,
            "byApp": per_app,
        }
        if tot >= MIN_THEME_FLOOR:
            themes_output.append(entry)
        else:
            suppressed_themes.append(entry)

    # Money summary (INR only, no estimation or annualisation)
    all_amounts_flat = []
    money_by_app = {}
    for k in ["paytm", "phonepe", "bharatpe"]:
        app_m_revs = [r for r in money_records if r["app"] == k]
        app_vals = sorted([a["amount"] for r in app_m_revs for a in r["amounts"]])
        all_amounts_flat.extend(app_vals)
        money_by_app[k] = {
            "merchantCount": len(app_m_revs),
            "mentionCount": len(app_vals),
            "minAmount": app_vals[0] if app_vals else 0,
            "medianAmount": round(percentile(app_vals, 0.5), 2) if app_vals else 0,
            "maxAmount": app_vals[-1] if app_vals else 0,
            "amounts": app_vals,
        }

    all_amounts_flat.sort()
    max_val = all_amounts_flat[-1] if all_amounts_flat else 0
    max_count = sum(1 for v in all_amounts_flat if v == max_val)

    buckets = [
        ("Under ₹100", 0, 99.99),
        ("₹100 – ₹499", 100, 499.99),
        ("₹500 – ₹1,999", 500, 1999.99),
        ("₹2,000 – ₹9,999", 2000, 9999.99),
        ("₹10,000+", 10000, float("inf")),
    ]
    bucket_dist = []
    for label, lo, hi in buckets:
        row = {"label": label, "total": 0, "paytm": 0, "phonepe": 0, "bharatpe": 0}
        for r in money_records:
            for a in r["amounts"]:
                if lo <= a["amount"] <= hi:
                    row["total"] += 1
                    row[r["app"]] += 1
        bucket_dist.append(row)

    # Switching matrix with per-1,000-reviews rate
    switching_pairs = Counter()
    for r in switching_records:
        src = APP_KEY_TO_CANON[r["app"]]
        for tgt in r["switchTargets"]:
            switching_pairs[(src, tgt)] += 1

    switching_table = []
    for (src, tgt), cnt in sorted(switching_pairs.items(), key=lambda x: (-x[1], x[0][0], x[0][1])):
        src_key = CANON_TO_APP_KEY[src]
        pool = app_summaries[src_key]["windowCount"]
        per_1k = round(cnt / pool * 1000, 1) if pool else 0
        switching_table.append(
            {
                "fromApp": src,
                "toApp": tgt,
                "count": cnt,
                "sourcePool": pool,
                "per1000": per_1k,
            }
        )

    total_window = len(all_window_reviews)
    out = {
        "generatedAt": raw["scrapedAt"],
        "commonWindow": {
            "start": common_start,
            "end": common_end,
            "totalReviews": total_window,
        },
        "minThemeFloor": MIN_THEME_FLOOR,
        "apps": app_summaries,
        "themes": themes_output,
        "suppressedThemes": suppressed_themes,
        "money": {
            "totalMerchants": len(money_records),
            "merchantSharePct": round(len(money_records) / total_window * 100, 1) if total_window else 0,
            "totalAmounts": len(all_amounts_flat),
            "minAmount": all_amounts_flat[0] if all_amounts_flat else 0,
            "medianAmount": round(percentile(all_amounts_flat, 0.5), 2) if all_amounts_flat else 0,
            "maxAmount": max_val,
            "maxAmountCount": max_count,
            "byApp": money_by_app,
            "buckets": bucket_dist,
            "records": money_records,
        },
        "switching": {
            "totalReviews": len(switching_records),
            "totalMentions": sum(row["count"] for row in switching_table),
            "table": switching_table,
            "records": switching_records,
        },
        "reviews": all_window_reviews,
    }

    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== MONEY EXTRACTION (INR ONLY) ===")
    print(f"  Merchants: {len(money_records)} of {total_window} ({out['money']['merchantSharePct']}%) | Amounts: {len(all_amounts_flat)}")
    print(f"  Median: ₹{out['money']['medianAmount']} | Range: ₹{out['money']['minAmount']} – ₹{max_val} (max n={max_count})")
    for k in ["paytm", "phonepe", "bharatpe"]:
        m = money_by_app[k]
        print(f"  {k:9s}: {m['merchantCount']} merchants, {m['mentionCount']} amounts, median ₹{m['medianAmount']}, range ₹{m['minAmount']}–₹{m['maxAmount']}")
    for r in money_records:
        amts = ", ".join(f"₹{a['amount']} [{a['kind']}: '{a['literal']}']" for a in r["amounts"])
        print(f"    [{r['app']:8s} {r['date']} {r['score']}* | {r['user']}] {amts}")

    print(f"\n=== SWITCHING TABLE (with per-1,000) ===")
    for row in switching_table:
        print(f"  {row['fromApp']:10s} -> {row['toApp']:12s}: {row['count']} (pool={row['sourcePool']}, {row['per1000']}/1k)")


if __name__ == "__main__":
    main()
