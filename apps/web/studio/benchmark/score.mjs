// Deterministic scoring for the Malayalam benchmark cases.
// A pass means the authored keyword/format check matched; it is not a
// native-speaker quality review.

export function score(response, check) {
  const text = String(response || '').trim();
  const lower = text.toLowerCase();
  const has = list => list.some(k => lower.includes(String(k).toLowerCase()));
  switch (check.type) {
    case 'any': return has(check.any);
    case 'malayalam_any': return (text.match(/[\u0D00-\u0D7F]/g) || []).length >= (check.min_chars || 1) && has(check.any);
    case 'malayalam_min': return (text.match(/[\u0D00-\u0D7F]/g) || []).length >= check.min_chars;
    case 'choice': {
      // Prefer the answer at the end of the response; models may echo the question
      // with all three options first.
      const tail = text.slice(-160);
      const withParen = [...tail.matchAll(/\b([ABC])\)/g)];
      const bare = [...tail.matchAll(/\b([ABC])\b/g)];
      const m = withParen.length ? withParen[withParen.length - 1] : bare.length ? bare[bare.length - 1] : null;
      if (m) return m[1] === check.letter;
      return lower.includes(String(check.text).toLowerCase());
    }
    case 'word_count': return text.split(/\s+/).filter(Boolean).length === check.n && (!check.any || has(check.any));
    case 'uppercase': return /[A-Za-z]/.test(text) && text === text.toUpperCase();
    case 'comma_parts': return text.split(',').length === check.n;
    case 'startswith': return lower.startsWith(String(check.prefix).toLowerCase());
    case 'endswith': return text.endsWith(check.suffix);
    case 'sentence_count': return (text.match(/[.!?।]+/g) || []).length === check.n;
    case 'number_only': return /^\s*\d+\s*$/.test(text) && text.trim() === check.value;
    case 'bullet_lines': return text.split('\n').filter(l => /^\s*-\s+/.test(l)).length === check.n;
    default: return false;
  }
}
