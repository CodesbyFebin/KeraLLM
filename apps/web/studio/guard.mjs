/** KeraGuard — grounding validation and abstention for context-grounded answers.
 *
 * Deterministic heuristics: an answer is "grounded" when it shares at least one
 * content token (length >= 3, stop-words excluded) with the supplied context.
 * Ungrounded answers are flagged for abstention instead of being shown as fact.
 */

const STOP = new Set(('the and for with that this from are was were has have had not but you your its into than then they their them there here what which who how when where why will would can could should about after before between under over also only more most some such very just like made make does did been being is of in on to a an as at by or if it be we he she his her our no yes all any each other too').split(' '));

export function contentTokens(text) {
  const tokens = String(text || '').toLowerCase().match(/[\u0D00-\u0D7F]+|[a-z0-9]+/g) || [];
  return tokens.filter(t => !STOP.has(t) && t.length >= 3);
}

export function grounded(answer, context) {
  const ctx = contentTokens(context);
  if (!ctx.length) return false;
  const ans = contentTokens(answer);
  if (!ans.length) return false;
  // token equality or inflection-tolerant containment (ഇടുക്കി ↔ ഇടുക്കിയാണ്)
  return ans.some(a => ctx.some(c => c === a || c.includes(a) || a.includes(c)));
}

export function guardVerdict(answer, {context = null} = {}) {
  if (context === null) return {grounded: null, abstain: false};
  const ok = grounded(answer, context);
  return {grounded: ok, abstain: !ok};
}

const ABSTAIN = ['അറിയില്ല', 'വ്യക്തമല്ല', 'ഉറപ്പില്ല', 'cannot', "can't", 'not sure', "don't know", 'no information', 'unable', 'not mentioned', 'not provided', 'does not contain', 'context does not'];

export function isAbstention(text) {
  const lower = String(text || '').toLowerCase();
  return ABSTAIN.some(k => lower.includes(k));
}

export function abstentionText(language = 'en') {
  return language === 'ml'
    ? 'നൽകിയിരിക്കുന്ന സന്ദർഭത്തിൽ ഈ വിവരം ഇല്ല.'
    : 'The provided context does not contain this information.';
}
