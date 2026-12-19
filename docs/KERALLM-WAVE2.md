# Wave 2 — requirements 51–100

All numbered headings and proof criteria from the 24-page uploaded Wave 2 PDF are audited. The heading numbering overrides inconsistent later cross-references and the sequencing table. Source SHA-256 and proof paragraphs are recorded in [wave2.json](roadmap/wave2.json). Nothing marked partial is a claim of meeting the complete original acceptance criteria. The source assumption that real local WebGPU inference was already verified is not accepted as evidence.

## Consent and scope

Data donation is default-off and strictly local: no upload endpoint, no automatic capture, no training admission. Revocation deletes the pending export draft, not original chats, correction records, or exported files. No new voice recording feature ships before consent and dialect data gates. Existing explicit browser speech consent is unchanged.

## credibility

| ID | Feature | Status | Actual work | Remaining release gate |
|---:|---|---|---|---|
| 51 | Model auto-update with staged rollout | infra | No rollout claimed. Existing versioned PWA caching remains. | Signed model releases, isolated cohorts, pre-release checks and actual staged deployment; no degraded build should reach users before validation. |
| 52 | Answer freshness labels | partial | Answers carry generation date when known and unknown-source warning; pure dated-source freshness policy tested. | Source publication dates and policy per fact/domain must be validated; a generation timestamp is not an as-of fact date. |
| 53 | Conversation data donation switch | partial | Three scopes, default off, user-triggered local draft, separate manual export, revocation deletes pending draft; no network donation service. | Authenticated intake, verified consent and real receiving pipeline; exported copies cannot be recalled. |
| 54 | On-device rate limiter | partial | Local output caps for WASM/WebGPU/GGUF; configurable session charge including unknown usage reservations; budget display and exhaustion stop. | Actual six-hour thermal/battery soak, per-device ceilings; cloud/native provider caps unsupported. |
| 55 | Undo send and regenerate with memory | partial | Recover any visible user prompt, undo last local turn, regenerate through selected real local engine retaining superseded prior answer. | Cloud actions cannot be undone remotely; screen-reader evaluation and real inference across providers. |
| 56 | Malayalam UI parity audit, published | planned | No parity percentage claimed; mixed Malayalam/English UI remains. | Full string inventory, pseudo-localization and accessibility screenshot CI; native review. |
| 57 | Local model integrity check | partial | Client-side WebCrypto SHA-256 comparison against supplied trusted digest for files up to 256 MiB. | Trusted signed shard manifest, automatic load verification and repair of actual model caches. |

## paperwork

| ID | Feature | Status | Actual work | Remaining release gate |
|---:|---|---|---|---|
| 58 | School certificate and TC assistant | partner | School certificate and records request templates from Wave 1; no photo assistant or official acceptance claim. | Five schools, actual form rights/OCR, native reviewer, 20 accepted requests. |
| 59 | Electricity and water bill disputant | partner | Existing amount arithmetic not a tariff calculator. | Current authorized tariffs, real bills, OCR, slab rule verification and filed objections. |
| 60 | Ration-card and civil-supplies navigator | partner | No eligibility or procedural determination without verified circulars. | Current civil-supplies orders and ten official procedure checklists. |
| 61 | Hospital discharge summary translator | safeguard | No medical interpretation feature shipped. | Clinical/privacy governance, licensed real summaries and pharmacist-reviewed drug/dose round-trip. |
| 62 | Exam-answer structure coach | partial | Local typed-answer structure counts for paragraphs, words and bullets, with generic review suggestion. | Handwriting OCR, real teacher feedback on 30 answers and native alignment. |
| 63 | Bank and loan document explainer | safeguard | Existing exact source finder does not give financial advice. | Authorized real documents, professional review and citation alignment; no loan/default claims. |
| 64 | Right-to-Information request drafter | partner | Existing user-supplied request drafts not certified RTI filings. | Official addressee, fees and filing rules; actual accepted requests and reply comparison. |
| 65 | Court-notice first responder | safeguard | No court-notice interpretation or deadlines claimed. | Authorized legal references and lawyer-reviewed classification; safe escalation. |
| 66 | Panchayat birth and death record helper | partner | Existing certificate request drafts only. | Current LSGD forms, annexures, fees and two official panchayat correction paths. |

## language-trust

| ID | Feature | Status | Actual work | Remaining release gate |
|---:|---|---|---|---|
| 67 | Attested translation service mode | partner | No certification, signatures or registered reviewers claimed. | Real licensed reviewers and identity/credential verification, consent and legally valid attestations. |
| 68 | Cohort-based dialect leaderboard | partner | Existing tokenizer and benchmark evidence is not district model scores. | Consented cohorts, district eval and three external independent real-model runs. |
| 69 | Malayalam speech quality seal | partner | No speech seal published. | Prosody gold set, consented audio, independent vendor measurements and native review. |
| 70 | School dialect-switch classroom mode | partner | Existing beginner lesson UI only. | Native- and teacher-reviewed parallel dialect lessons, safeguarded classroom pilot. |
| 71 | Sandhi-aware text splitting API | planned | No unsupported sandhi splitter or accuracy scores. | 2,000 linguist-reviewed compounds and exact-match algorithm evaluation. |
| 72 | Kerala legal-reference answer mode | safeguard | No legal answer mode; existing source sentence finder is not legal advice. | Versioned Kerala rules, licensed sources, legal validation and actual 100-question abstention eval. |
| 73 | Malayalam-first RAG corpus, versioned public | partner | Existing local document RAG and seed registry, not public Kerala information corpus. | 500+ licensed provenance-stamped documents and reproducible 50-question retrieval suite. |
| 74 | Manglish-input mode on the model itself | planned | Known-word explicit transliteration remains available; no native model tuning claimed. | Consented Manglish RLHF data, training compute and held-out native evaluations. |
| 75 | Anti-deepfake voice attestation | infra | No audio authenticity classifier or biometric signing claim. | Actual voice generation, on-device secure key/signing and cross-device verifier; unsigned does not imply fake. |
| 76 | Caste, community and name-sensitivity linter | safeguard | No automated sensitive identity classification. | Native-reviewed sensitive passage data, bias and false-positive evaluation; avoid inferring caste/community. |

## low-hanging

| ID | Feature | Status | Actual work | Remaining release gate |
|---:|---|---|---|---|
| 77 | Malayalam word frequency heat-map in any text | partial | Segmenter frequency counts, top-ten highlight every matching token and seed dictionary lookup. | Measured 1,000-word low-end latency and wider lexicon coverage. |
| 78 | Reading time and difficulty estimate | partial | Reading time at explicit assumed 120 words/min, word/sentence counts. | No grade prediction; textbook calibration and comprehension study. |
| 79 | Quick save to a Malayalam notebook | partial | Local quick-save answer with source question, date, searchable notes and validated JSON import/export. | Native visual shaping validation and cross-script semantic search; no inferred translations. |
| 80 | One-tap Malayalam dictionary lookup from any app | infra | Existing in-app dictionary only. | OS share target on installed supported devices, three real apps tested. |
| 81 | Answer length presets | partial | 32/128/256 token presets for bounded engines, caps forwarded to actual providers; unsupported provider label. | Real 40-question inference suite; native/cloud cap enforcement absent. |
| 82 | Malayalam number words converter | partial | Exact reversible Malayalam place-value expressions over 0–10 crore, not cheque wording. | Native-reviewed natural number words and 500-case legal/linguistic validation. |
| 83 | Dark mode with Malayalam-optimized contrast | partial | Existing theme plus improved dark contrast variables and larger display mode. | Full WCAG AA audit of all rendered styles and screenshot-based accessibility tests. |
| 84 | Voice memo to reminder | planned | No new voice memo recording or scheduled notification feature. | Consented speech pipeline, real notification scheduling on target OS and twenty screen-reader-tested reminders. |
| 85 | Kerala holiday and exam-date overlay | partner | No unverifiable holiday/exam dates published. | One-year official calendar and refreshed per-entry provenance. |

## hidden-gems

| ID | Feature | Status | Actual work | Remaining release gate |
|---:|---|---|---|---|
| 86 | Kerala place-name gazetteer with spellings | partner | No bulk place-name data acquired. | 3,000 authorized entries with aliases, held-out district-specific lookup. |
| 87 | Common Malayalam names lexicon | safeguard | No identity/name data collection or names lexicon published. | Consented opt-in name records, restricted access and held-out voice eval. |
| 88 | Verb conjugation engine, open source | planned | No morphological conjugation engine claimed. | Linguist-reviewed 2,000 forms including irregulars. |
| 89 | Malayalam text readability formula | partial | Text counts and explicit time heuristic used in frequency view. | No calibrated readability formula or class levels without native reader study. |
| 90 | Redaction corpus and PII benchmark for Malayalam | partner | Existing heuristic redaction and validation fixtures retained. | Licensed 1,000 annotated privacy-safe documents and three real scrubber comparisons. |
| 91 | Conjunct rendering compatibility matrix | partial | Existing generated 200-case visual shaping viewer, previous actual PDF extraction evidence. | Multi-browser/font/office matrix and objective shaping tests, not invented pass/fail. |
| 92 | Malayalam speech dataset documentation standard | partial | Versioned speech metadata JSON schema, executable validator, duplicate and missing-consent validation. | Three actual in-house corpora and one external dataset not supplied; metadata validity is not consent or quality proof. |
| 93 | School syllabus concept map | partner | Existing beginner learning content only. | Authorized SCERT math/language curriculum and teacher spot-checks across classes 5–10. |

## underdog

| ID | Feature | Status | Actual work | Remaining release gate |
|---:|---|---|---|---|
| 94 | Elder mode with large Malayalam and slow voice | partial | Persisted elder display mode, larger tap targets, slower local speech and repeat answer. | Ten real elder user sessions, installed local Malayalam voice and accessibility review. |
| 95 | Offline WhatsApp import for answers | infra | Existing local paste/plain output and export controls only. | Installed OS share integration, real WhatsApp round-trip; no access to external conversations. |
| 96 | One-finger tap typing aid for Malayalam | partial | Two-tap enlarged Malayalam letter insertion, space and grapheme undo. | No snapping/frequency optimization or full conjunct keyboard; real motor-accessibility pilot. |
| 97 | Low-memory model mode for old phones | partial | Explicit 135M CPU mode restricts context to two prior messages, input bounds, 64 token cap, no RAG and model label. | Actual 2 GB RAM phone test and real model generation. |
| 98 | Voice diary with Malayalam search | partner | No new voice diary recording; local typed notebook is separate. | Consent, dialect atlas recordings, local ASR and month-long spoken recall test. |
| 99 | Malayalam proverbs engine | partial | Eight authored proverbs with approximate English equivalents, browsable without model. | 300 native-reviewed entries, situation-match evaluation and two reviewers. |
| 100 | Flood and disaster info mode | partial | Dated, locally bundled official KSDMA emergency directory contacts and concise sourced guidance. | No current shelter list, live alerts/SMS update or measured low-end offline latency; verify current official instructions. |

## Emergency information sources

KSDMA [2026 directory](https://sdma.kerala.gov.in/wp-content/uploads/2026/06/Directory-wpn.pdf#page=2) was consulted on 19 December 2026. [Flood guidance](https://sdma.kerala.gov.in/wp-content/uploads/2018/11/13-Kannur-Final.pdf#page=322) and [continued guidance](https://sdma.kerala.gov.in/wp-content/uploads/2018/11/13-Kannur-Final.pdf#page=323) are paraphrased with Malayalam text. These are offline references, not a real-time service and not a shelter directory. No emergency-availability guarantee or SMS update claim.

## Speech metadata standard

[Speech metadata schema](../training/v3/datasets/speech-metadata.schema.json) and [validator](../training/v3/datasets/validate_speech_metadata.py) check explicit metadata fields, unique recording IDs, consent receipt references and SHA-256-shaped digests. Metadata presence does not establish legal consent, verify the file digest, inspect audio, certify license or validate speech quality. No real recordings are included.
