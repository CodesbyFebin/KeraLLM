# Scoring notes and reviewed discrepancies

Scorer: `apps/web/studio/benchmark/score.mjs`, version 1 (unchanged since RC3).
All baselines (Qwen3-0.6B, SmolLM2-135M, KeraManglish, held-out, system-level)
were scored with this version.

## Human-reviewed discrepancy — `mcnv-11` (KeraManglish, 200-case set)

| | |
|---|---|
| Prompt | ഇനിപ്പറയുന്ന മംഗ്ലീഷ് വാക്യം മലയാളം ലിപിയിൽ എഴുതുക: Njangal kadalil poyi. |
| Engine output | ഞങ്ങൾ കടലിൽ പോയി. |
| Check | `malayalam_any`, min_chars 5, any `["കടൽ"]` → FAIL |
| Why it fails | the check keyword `കടൽ` is not a substring of the inflected `കടലിൽ` |
| Human review | the conversion is correct → should pass |

The recorded score stays **24/25 (96%)** because the scorer is unchanged. If the
check keyword is widened, bump the scorer version and rescore every baseline
consistently (qwen3, smollm2, keramanglish, held-out, system-level).

No other discrepancy has been reviewed.

## Human-reviewed discrepancies — KeraTranslate (opus-mt-en-ml int8 ONNX)

| Case | Output | Check keyword | Review |
|---|---|---|---|
| tran-02 | ഞാൻ സ്കൂളിൽ പോകുന്നു. | `സ്കൂൾ` | correct translation; inflected `സ്കൂളിൽ` does not contain the keyword → should pass |
| tran-10 | ഞാൻ എന്റെ രാജ്യത്തെ സ്നേഹിക്കുന്നു. | `രാജ്യം`, `സ്നേഹം` | correct; inflected `രാജ്യത്തെ` / `സ്നേഹിക്കുന്നു` do not contain the keywords → should pass |
| htran-09 (held-out) | ഞാൻ എന്നും സ്കൂളിൽ പോകും. | `സ്കൂൾ` | correct; same inflection issue → should pass |

Genuine quality misses (no review dispute): tran-17 (`ബാറടിക്കുന്നുണ്ട്`),
tran-19 (`പൂൎവ്വാനന്ദം`), htran-07 (`മീനം`).

Recorded scores stay at scorer v1: KeraTranslate 15/20 (75.0%) and 8/10 (80.0%).
A scorer v2 (keyword stem matching) would need every baseline rescored.
