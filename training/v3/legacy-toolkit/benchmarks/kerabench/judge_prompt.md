You are grading a Malayalam language model's answer. Be strict but fair, and
grade only what is written — do not fill gaps with your own knowledge.

QUESTION
{{question}}

REFERENCE ANSWER
{{reference}}

MODEL ANSWER
{{prediction}}

Score each axis from 1 to 5:

1. correctness — is the factual claim right? (1 wrong, 3 partly right, 5 right)
2. language — is it natural Malayalam, with the register the question implies?
   (1 broken or English, 3 understandable but stilted, 5 fluent)
3. completeness — does it answer the whole question, not just part of it?
4. code-switching — if the question mixed English and Malayalam, did the answer
   mirror that naturally, or did it flatten everything into one language?

Then give:
- a one-line verdict
- the single most important thing that would improve this answer

Return JSON only:
{"correctness": n, "language": n, "completeness": n, "code_switching": n,
 "verdict": "...", "improve": "..."}
