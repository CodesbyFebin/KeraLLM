# KeraLLM — Funding & Compute Brief (verified sources only)

**Date: 2026-12-19.** Every claim below was checked against the named source during this
build. Where a number could not be verified, that is stated explicitly. Claims from the
project proposal that could NOT be verified are listed at the end — **do not** put them
in funding applications without independent confirmation.

---

## Verified: IndiaAI Compute Portal — compute.indiaai.gov.in

Checked live during this build. Government of India portal ("Making AI Compute, Network,
Storage and Platform Services on Cloud Available at Affordable Rates"), run by IndiaAI
IBD / MeitY's BISAG-N (build 3.0.2, page updated 14-11-2026).

- **Who can apply:** Academia, Researchers, PhD Scholars, Students, Startups, MSMEs, Industry.
- **Scale today:** 414 registered end users; **13 empaneled providers** — Jio Platforms,
  Tata Communications, E2E Networks, Yotta, NTT/Neysa, Sify, NxtGen among them.
- **Subsidy:** confirmed — "IndiaAI subsidizes approved projects, but users must bear
  additional costs beyond the subsidy." Percentage not published on the page we checked.
- **Process:** DigiLocker/e-Pramaan/Jan Parichay sign-in → verification → end-user
  registration → compute request with draft bill (includes subsidy request).
- **Auto-approval:** requests **under 5,000 GPU hours are auto-approved**; above that,
  the PMEC committee approves. Submissions accepted 1st–25th of the month; approvals
  published on the 10th of the next month.
- **Startup eligibility (from the portal's FAQ):** DPIIT recognition, AI/ML experience,
  "Annual rev 50 Lacs or Funding of INR 100 Lacs".
- **NOT verified:** any hourly rate — including the "₹65/hour" figure. Rates live behind
  the portal's price calculator (a separate page that did not respond during this check).
  GPU model lists sit in an empanelled-GPUs PDF we did not open.

**Action for KeraLLM:** register the org (needs DPIIT recognition first — see KSUM below),
request a Nano+Mini CPT budget (est. 4,000–4,500 GPU-hours for the first two tiers;
see training/configs for per-tier estimates) to stay under the 5,000-hour auto-approval
threshold for the first run.

## Verified: AI4Bharat — ai4bharat.iitm.ac.in (ai4bharat.org redirects here)

Research lab at IIT Madras for Indian-language AI, funded by **MeitY grants**, working
within the Data Management Unit of **Bhashini**. Sponsors listed: MeitY, Rohini Nilekani
Philanthropies, EkStep, C-DAC, Microsoft, Google, Yotta.

- Relevant assets: **Sangraha** and IndicCorpora training corpora, **Airavata** (Indic LLM),
  IndicBERT/IndicBART, **IndicTrans2** (22 languages incl. Malayalam per its "all 22
  scheduled languages" claim), IndicXlit transliteration, IndicWhisper ASR.
- **NOT verified:** any Malayalam-specific artifact on the page (Malayalam is covered
  only by the 22-language umbrella claim); IndicLLMSuite was not named on the site;
  collaboration/partnership process and data licensing terms (site content © 2024, may
  be stale — re-verify before depending on it).

**Action for KeraLLM:** approach for Sangraha/IndicCorpV2 Malayalam data access and
IndicTrans2-distilled synthetic parallel data; align KeraBench tasks with their
evaluation formats to enable comparison.

## Verified: ICFOSS — icfoss.in

Autonomous "Govt. of Kerala Initiative" (est. 2009), an FOSS nodal agency bridging
industry/academia/communities/government; content CC BY-SA 3.0. Contactable at
Greenfield Stadium, Karyavattom, Thiruvananthapuram; (use official contact page); +91 471-2413012.

- **NOT verified:** any funding/grant amounts or applications (homepage lists PhD
  programs, fellowships, internships, "Supporting Passionate Startups" — no terms
  on-page); **no AI/LLM/Indic-language initiatives visible** on the homepage.

**Action for KeraLLM:** contact directly (open-source mandate aligns with KeraLLM's
license plans) for introductions to Kerala government Malayalam-content holders; treat
as a partnership channel, not a confirmed funder.

## Verified: IndiaAI Mission — budget and compute scale

The mission's own portal (indiaai.gov.in) was unreachable from this environment
(connection timeout, three attempts). However, the Cabinet approval is corroborated by
PIB's press-release snippet (title "Cabinet Approves Ambitious IndiaAI Mission", figure
"10,371.92 crore") plus five independent secondary sources, all consistent:

- **Union Cabinet approved the IndiaAI Mission on 7 March 2024** with a **five-year
  outlay of ₹10,371.92 crore** (PIB PressRelease PRID 2012355, per search snippets;
  PIB pages themselves return 403 to this environment's fetchers — re-open from India
  before citing in an application).
- Compute pillar target commonly reported as **10,000+ GPUs public-private capacity**;
  an Economic Times report (May 2025) says GPU tender round 2 expected ~15,000 GPUs
  under a "Rs 10,000-crore budget" (rounded media figure — use the precise ₹10,371.92
  crore from PIB).
- **Compute subsidy mechanics are on the verified Compute Portal section above** —
  the ₹65/hour rate remains unverified; it is NOT part of any checked page.

**Action:** cite the mission budget with the PIB reference above; treat any hourly GPU
rate as "per the portal's price calculator, to be confirmed at application time".

## Verified (secondary sources): Kerala Startup Mission — grants

startupmission.kerala.gov.in was unreachable from this environment (timeout), but its
grant portal (grants.startupmission.in — "Innovation Grant Portal") responds, and
program figures are corroborated by KSUM's own FAQ/scheme snippets and Kerala
Government Order G.O.(Rt)No.106/2023/ITD (dated 19-05-2023):

- **Innovation Grant** (4 stages): Idea Grant, Productization Grant (up to **₹3 lakh**
  per one guidelines snippet), Market Access/Acceleration grants; **upper limit of
  innovation-grant support to a startup is ₹15 lakh** (KSUM FAQ), and startups that
  have not availed Idea/Productization/Market-acceleration grants are eligible for up
  to **₹15 lakh** (G.O. 106/2023/ITD); standard Idea Grant is **up to ₹5 lakh**.
- **Seed fund:** ₹5 lakh at 6% interest (KSUM FAQ snippet).
- **Scaleup Grant:** up to **₹15 lakh**, with revenue/investment eligibility
  (₹10 lakh revenue in last 6 months OR minimum investment threshold — snippet-truncated;
  verify the exact clause on KSUM's site).

Confidence: figures appear in KSUM's own documents via search snippets, but the pages
themselves were not opened from here — **re-verify at grants.startupmission.in before
writing them into an application.**

**Action for KeraLLM:** KSUM Innovation Grant (₹15 lakh ceiling) is the right first
instrument for the KeraBench authoring + tokenizer-expansion phase; DPIIT recognition
(needed for the IndiaAI Compute Portal) can be sought in parallel.

## Claims from the proposal — UNVERIFIED, do not use in applications

| Claim | Status |
| --- | --- |
| "₹65/hour GPU rate" | Not verifiable from the Compute Portal without the price calculator; treat as unconfirmed |
| "₹1 crore allocation" | Not found on any checked page (the verified mission outlay is ₹10,371.92 crore total — no KeraLLM-specific allocation exists) |
| Dataset sizes for FineWeb-Edu-ml / Sangraha / IndicCorpV2 / Aya (Malayalam) | Not downloaded (HF 429 in this environment); sizes unknown |
| Model licenses for proposed bases (Qwen etc. "Apache-2.0") | Stated from prior knowledge, not re-verified against the license files in this build — check each repo before training |
| Government eligibility beyond what the Compute Portal FAQ states | Unverified |

## Funding narrative for applications (all from verified sources above)

1. KeraLLM targets **Malayalam**, a scheduled Indian language underserved by
   general-purpose LLMs (measured: 26 tokens/word fragmentation on an English-first
   tokenizer — `tokenizer/eval/ANALYSIS.md`).
2. Deliverables are open (GGUF/ONNX/MLC artifacts + a browser app that runs them
   offline) — aligned with IndiaAI's subsidized-compute mission and AI4Bharat's
   open-source model.
3. First compute ask is deliberately under the auto-approval threshold (≤5,000 GPU-hours).
4. Compute partners (13 empaneled) offer India-hosted infrastructure.
