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
