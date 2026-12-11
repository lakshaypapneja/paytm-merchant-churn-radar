# Soundbox Billing Complaints: 54 Recent Paytm Merchant Reviews

An independent, zero-login single-page audit of public Google Play reviews for **Paytm for Business** (`com.paytm.business`), benchmarked over the exact same 38-day window against **PhonePe Business** (`com.phonepe.app.business`) and **BharatPe for Business** (`com.bharatpe.app`).

## Verified Data & Common Window
- **Packages verified live from Google Play India (`country="in"`, `lang="en"`):**
  - `com.paytm.business` — Paytm for Business (2,000 newest retrieved via our scraper's 2,000-review cap: `2026-10-21` to `2026-12-10`)
  - `com.phonepe.app.business` — PhonePe Business (2,000 newest retrieved: `2026-05-29` to `2026-12-10`)
  - `com.bharatpe.app` — BharatPe for Business (2,000 newest retrieved: `2026-11-03` to `2026-12-10`)
- **Aligned Common Window (`2026-11-03` to `2026-12-10`, 38 days, n = 3,765):**
  - Paytm for Business: **1,451** reviews (`4.16★` avg, `19.0%` 1–2★)
  - PhonePe Business: **314** reviews (`2.51★` avg, `60.2%` 1–2★)
  - BharatPe for Business: **2,000** reviews (`4.42★` avg, `12.1%` 1–2★)

## Guardrails
- Every number on the page traces strictly to the 3,765-review common window.
- Google Play Store reviews are self-selected, skewed toward unhappy users, and are not a representative merchant survey.
- Every statement about merchant experience is a merchant-reported quote; nothing states any company's conduct as fact.
- The 15-review floor applies to combined theme totals only (per-app cells can be below 15).
- Explicit Indian Rupee (INR) amounts are extracted verbatim with zero estimation or annualisation (non-INR currencies such as taka are excluded).

## Rebuild & Run Locally

```bash
python3 scripts/scrape_reviews.py
python3 scripts/build_data.py
python3 -m http.server 8770
# Open http://localhost:8770
```

---
Built independently by Lakshay Papneja (`thefinancialnerds@gmail.com` · `lakshaypapneja.me`) from public Google Play reviews.
