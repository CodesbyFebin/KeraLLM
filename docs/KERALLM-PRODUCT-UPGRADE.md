# KeraLLM 3.0 — uploaded product expansion audit

All 50 requirements from the uploaded markdown are tracked. Original acceptance checks remain gates; local feature tests do not substitute for native review, third-party rights, hardware performance or deployment evidence. See [machine-readable audit](roadmap/product-upgrade.json) for exact scope and acceptance criteria. No mocks, simulations, fictional official records or synthetic model scores are shipped.

## Next — must-have

| # | Requirement | Status | Actual work | Remaining acceptance gate |
|---:|---|---|---|---|
| 1 | Install in one tap, pick the model from the device | partial | Install prompt plus actual adapter and RAM probe; three catalog Qwen3 IDs, consent still required. | Exact download size and measured 4 GB phone latency unavailable; device estimates are not proof. |
| 2 | On-device usage meter | partial | In-session elapsed time, actual reported tokens, UTF-8 output bytes and optional battery level change. | Network transfer and power measurement reconciliation not implemented. |
| 3 | Honest model card, in-app | partial | In-app model identity, upstream source and limitations for each runtime. | Licenses of arbitrary user or gateway models cannot be verified; model weights not live-verified. |
| 4 | Degradation ladder with a reason at every rung | planned | Existing provider selection and explicit failure messages preserved. | No automatic multi-model fallback or source-verified cached answers; GPU and failure-path hardware testing required. |
| 5 | Curated Malayalam prompt library | partial | 60 authored, three-input Malayalam deterministic drafting templates; text export. | Native review of every draft and actual recipient suitability pending. |
| 6 | Export that survives Malayalam shaping | partial | Print-friendly lesson page and local chat PNG; JSON/text export retained. | Full PDF/DOCX font embedding and exact text round-trip not verified. |
| 7 | Delta updates and rollback | infra | Existing versioned PWA cache. | Signed incremental model distribution and rollback with actual model artifacts required. |
| 8 | Local error log, opt-in export | partial | Local sanitized exception-category and time records, bounded history, export/delete and no upload. | No full crash dump, external crash telemetry or process crash recovery claim. |

## Problem solvers

| # | Requirement | Status | Actual work | Remaining acceptance gate |
|---:|---|---|---|---|
| 9 | Form filler from a photo | partner | No new photo form converter. | Authorized real forms, Malayalam OCR, native field validation. |
| 10 | Government circular explainer | partial | Local source sentence finder returns exact matching sentences with ordinal citations. | No legal summary, photo OCR or verified interpretation. |
| 11 | Scheme eligibility checker with citations | partner | No eligibility decisions. | Versioned official rules, authorized sources and qualified review; no invented benefits. |
| 12 | Malayalam handwriting to text | partner | No handwriting OCR claims. | Licensed real handwriting and held-out OCR evaluation. |
| 13 | Shop credit ledger from voice and photos | planned | No shop financial ledger shipped in this change. | Merchant workflow, voice/photo transcription validation, genuine reconciliations and privacy. |
| 14 | Prescription reader, with hard limits | safeguard | No prescription interpretation feature. | Clinical governance, authorized validated OCR and pharmacist confirmation; no guessed doses. |
| 15 | Timetable parser from photographed boards | partner | No transport board OCR. | Rights-cleared real board photos and verified route/time parsing. |
| 16 | Land document jargon buster | safeguard | No land document legal advice feature. | Reviewed glossary, verified legal sources and professional review. |
| 17 | Complaint drafter | partial | Complaint drafts available in multiple local template categories. | Voice recognition depends on browser consent; correct official addressee and real response rates unverified. |

## Competitor killers

| # | Requirement | Status | Actual work | Remaining acceptance gate |
|---:|---|---|---|---|
| 18 | Published per-dialect scores | planned | Existing 104-item seed KeraBench. | Native dialect-labelled held-out datasets and authentic model outputs required. |
| 19 | Chillu-safe text API | partial | NFC, known legacy chillu folding, optional digit normalization, ZWNJ preservation and warnings. | No general spelling/conjunct repair or native-reviewed full reference corpus. |
| 20 | Manglish autocorrect that does not fight the user | partial | Explicit opt-in known-word transliteration and undo; unknown words left unchanged. | No statistical autocorrect or held-out intent validation. |
| 21 | Malayalam number, date and currency normaliser | partial | Exact paise parser incl Malayalam digits and lakh/crore; strict dd/mm/yyyy and Malayalam month dates, canonical render. | Broader colloquial forms and native review pending. |
| 22 | Font and shaping test suite, published free | partial | 200 conjunct/vowel combinations shown in font selection viewer. | Generated specimens are not reviewed and no objective per-font pass/fail claimed. |
| 23 | Dialect-preserving summariser | planned | No dialect-specific quality claim. | Consented speech and native rating, actual model generation. |
| 24 | Refusal behaviour written for Kerala, not translated from English | planned | Existing benchmark safety tasks, fixture metrics not model safety evidence. | Native-reviewed refusal set and raters; real model outputs. |
| 25 | Offline answer cache for the 200 most asked questions | partner | No stale or invented government answer cache. | 200 verified sourced answers, freshness and offline latency tests. |

## Low-hanging fruit

| # | Requirement | Status | Actual work | Remaining acceptance gate |
|---:|---|---|---|---|
| 26 | Share a chat as an image | partial | Local PNG export of current completed chat; grapheme-based wrapping and Malayalam font stack. | Visual rendering review on three screen sizes not completed. |
| 27 | Long-press any word to explain it | partial | Searchable local seed dictionary with meaning and example. | No long-press lookup, morphological roots or 95% coverage. |
| 28 | Word of the day, on device | partial | Deterministic on-device daily word and local example speech, 32 entries. | 365 distinct reviewed entries and installed Malayalam audio required. |
| 29 | Read aloud any pasted text | partial | Sentence-by-sentence local-only speech, rate adjustment and explicit unavailable message. | Real Malayalam voice and audio quality require installed voice. |
| 30 | Print-friendly lesson sheets | partial | Printable A4 quiz with answer key page, locally bundled display fonts. | Physical printer and shaping validation pending. |
| 31 | Class leaderboard without accounts | infra | No LAN leaderboard. | Local authenticated discovery, safeguarding and multi-device real testing; no-account does not eliminate consent obligations. |
| 32 | Transliteration toggle in the composer | partial | Known Manglish word conversion on explicit composer button and undo. | Limited seed list, not a full transliteration engine/keyboard. |
| 33 | Offline English–Malayalam dictionary | partial | 32 original seed entries searchable offline in both directions. | 50k licensed entries, attribution and packaged size gate. |
| 34 | Festival calendar with district variations | partner | No calendar dates published without authoritative sources. | Verified district source calendar and updates. |

## Hidden gems

| # | Requirement | Status | Actual work | Remaining acceptance gate |
|---:|---|---|---|---|
| 35 | Tokenizer fertility dashboard | partial | Real seven-artifact tokenizer fertility table from previously executed measurements. | Twelve artifact runs, monthly refresh and public held-out corpus not available. |
| 36 | Malayalam text normalisation corpus | partial | Tested deterministic normalizer plus authored test cases. | 1,000 native-reviewed pairs and redistribution rights required. |
| 37 | Synthetic code-switch generator | planned | No generated corpus admitted to training; synthetic text would not count as real speech. | Rule generator and independent grammatical validation. |
| 38 | Speech error taxonomy | partner | No speaker error counts presented. | Consented recordings and teacher-reviewed phonetic error labels. |
| 39 | Form schema registry | partner | No official form schema claims. | Ten authorized forms with field metadata and validated render/fill UI. |
| 40 | OCR ground truth from old newspapers | partner | No archival labels fabricated. | Licensed scans, double annotation and agreement evidence. |
| 41 | Prosody-annotated sentence set for TTS | partner | No prosody dataset fabricated. | Consented or authored sentences, two independent annotators. |
| 42 | Teach-me mode | partial | Teach-me prompt stages a rule/example/common mistake request through existing real engine. | No inference result or teacher preference score claimed. |

## Underdog features

| # | Requirement | Status | Actual work | Remaining acceptance gate |
|---:|---|---|---|---|
| 43 | Feature-phone gateway | partner | No phone numbers provisioned. | Authorized telecom/SMS provider, credentials, privacy and real calls. |
| 44 | Voice-only mode | partial | Existing explicit browser speech input and local read-aloud speed/stop. | No screen-off voice-only navigation, repeat/confirm lifecycle or phone testing. |
| 45 | Switch-access input | safeguard | No certified accessibility scanning interface claimed. | Co-design, keyboard/switch navigation and user testing. |
| 46 | Ask-an-elder register | partial | Respectful formal Malayalam register prompt staged through existing engine. | No native elder rating or model output guarantee. |
| 47 | Children's story mode | safeguard | No child-directed generation enabled in this change. | Local-only guardrails, parental controls, bounded vocabulary and child-safety review. |
| 48 | District slang of the week | partner | No unverified slang attribution published. | 52 district-native reviewed entries and source permissions. |
| 49 | Print-shop mode | planned | Existing chat PNG is not a print-shop export. | A2 300 dpi layout, font embedding and physical proof. |
| 50 | Low-bandwidth answer mode | partial | Compact local generation displays grapheme-safe max 2,048 UTF-8 bytes only after completion, blocks cloud in mode. | Not a network transport limit, 2G performance or live generation verified. |


## Model card sources

Upstream base model cards declare Apache-2.0: [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B), [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B), [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B). These statements apply to base models, not independently verified license declarations for every conversion or arbitrary user model. The WebLLM model IDs were checked against the pinned installed catalog. VRAM estimates are explicitly distinguished from compressed download sizes.
