# Paytm Merchant Churn Radar

An independent, zero-login single-page dashboard benchmarking public Google Play reviews across **Paytm for Business** (`com.paytm.business`), **PhonePe Business** (`com.phonepe.app.business`), and **BharatPe for Business** (`com.bharatpe.app`).

## Verified Data & Common Window
- **Packages verified live from Google Play India (`country="in"`, `lang="en"`):**
  - `com.paytm.business` — Paytm for Business (2,000 newest retrieved: `2026-10-21` to `2026-12-10`)
  - `com.phonepe.app.business` — PhonePe Business (2,000 newest retrieved: `2026-05-29` to `2026-12-10`)
  - `com.bharatpe.app` — BharatPe for Business (2,000 newest retrieved: `2026-11-03` to `2026-12-10`)
- **Aligned Common Window (`2026-11-03` to `2026-12-10`, 38 days):**
  - Paytm for Business: **1,451** reviews (`4.16★` avg, `19.0%` 1–2★)
  - PhonePe Business: **314** reviews (`2.51★` avg, `60.2%` 1–2★)
  - BharatPe for Business: **2,000** reviews (`4.42★` avg, `12.1%` 1–2★)
- **12-Month Ratings Over Time (`2026-01` – `2026-12`):** Dedicated 12-month history pull (`38,233` public reviews across all three apps).

## Guardrails
- Google Play Store sampling is skewed toward unhappy users and is not a representative merchant survey.
- Every operational theme, rupee amount, and switching quote is explicitly labelled **merchant-reported**; no claim about any company's conduct is stated as fact.
- Every displayed theme clears the **15-review floor**.
- Every extracted rupee amount appears verbatim in its cited source review, with zero estimation or annualisation.

## Rebuild & Run Locally

```bash
python3 scripts/scrape_reviews.py
python3 scripts/scrape_monthly_history.py
python3 scripts/build_data.py
python3 -m http.server 8770
# Open http://localhost:8770
```

---
Built independently by Lakshay Papneja (`thefinancialnerds@gmail.com` · `lakshaypapneja.me`) from public Google Play reviews.
