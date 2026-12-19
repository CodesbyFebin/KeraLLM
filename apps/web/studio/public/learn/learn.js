/* KeraLearn — Malayalam learning module.
 *
 * Everything here is real and offline: curated script data, generated exercises,
 * scoring, and progress stored on the device. No model is used to teach grammar
 * or pronunciation — the curated data is the authority, and the small in-browser
 * model is not consulted for lessons.
 */
(function () {
  'use strict';

  var LS_KEY = 'kerallm-learn-v1';
  var $ = function (s) { return document.querySelector(s); };
  var $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };

  var S = {
    alphabet: null,
    vocab: null,
    screen: 'alphabet',
    group: 'vowels',
    deck: 'greetings',
    progress: {
      letters: {},     // letter -> { heard: n, known: bool }
      vocab: {},       // word -> box 0..3
      quiz: { asked: 0, correct: 0, byType: {} },
      manglish: { asked: 0, correct: 0 },
      days: [],        // ISO dates seen
      streak: 0
    },
    quiz: null,
    card: null
  };

  // ---------------------------------------------------------------- storage --
  function loadProgress() {
    try {
      var raw = localStorage.getItem(LS_KEY);
      if (raw) {
        var p = JSON.parse(raw);
        if (p && typeof p === 'object') S.progress = Object.assign(S.progress, p);
      }
    } catch (e) { /* corrupt or blocked: start fresh */ }
    touchDay();
  }

  function saveProgress() {
    try { localStorage.setItem(LS_KEY, JSON.stringify(S.progress)); } catch (e) { status('Browser storage unavailable: progress is session-only.'); }
  }

  function touchDay() {
    var today = new Date().toISOString().slice(0, 10);
    var days = S.progress.days || [];
    if (days[days.length - 1] !== today) {
      days.push(today);
      S.progress.days = days.slice(-60);
      // streak: consecutive calendar days ending today
      var streak = 1;
      for (var i = S.progress.days.length - 1; i > 0; i--) {
        var a = new Date(S.progress.days[i]);
        var b = new Date(S.progress.days[i - 1]);
        if (Math.round((a - b) / 86400000) === 1) streak++; else break;
      }
      S.progress.streak = streak;
      saveProgress();
    }
  }

  // ----------------------------------------------------------------- speech --
  var voice = { ready: false, name: null };

  function pickVoice() {
    if (!('speechSynthesis' in window)) return;
    var voices = window.speechSynthesis.getVoices() || [];
    var ml = voices.filter(function (v) { return v.localService && (v.lang || '').toLowerCase().indexOf('ml') === 0; });
    voice.ready = ml.length > 0;
    voice.name = ml.length ? ml[0].name : null;
  }

  // Recorded Malayalam audio, generated once with Sarvam TTS and shipped with the
  // app. The browser voice is only a fallback: on most machines there is no
  // Malayalam voice installed, and the ones that exist mispronounce conjuncts.
  var activeAudio = null;
  function stopAudio() {
    if (activeAudio) { activeAudio.pause(); activeAudio = null; }
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  }

  function status(text) { $('#audioStatus').textContent = text; }

  async function speak(text, clipKey) {
    stopAudio();
    if (clipKey && /^(vowels|marks|consonants|chillu|conjuncts)-[0-9]+$/.test(clipKey)) {
      var audio = new Audio('lesson-data/audio/' + clipKey + '.mp3');
      activeAudio = audio;
      try {
        await audio.play();
        if (activeAudio !== audio) return false;
        status('Playing bundled Malayalam audio.');
        return true;
      } catch (e) {
        if (activeAudio !== audio) return false;
        status('Could not play bundled audio. Try again.');
        return false;
      }
    }
    if (!('speechSynthesis' in window)) { status('No local Malayalam voice available.'); return false; }
    var voice = window.speechSynthesis.getVoices().find(function (v) {
      return v.localService && (v.lang || '').toLowerCase().indexOf('ml') === 0;
    });
    if (!voice) { status('Install an on-device Malayalam voice for vocabulary audio.'); return false; }
    var u = new SpeechSynthesisUtterance(text);
    u.lang = 'ml-IN'; u.voice = voice; u.rate = 0.85;
    u.onstart = function () { status('Playing on-device Malayalam speech.'); };
    u.onerror = function () { status('Local speech failed.'); };
    window.speechSynthesis.speak(u);
    return false; // do not record an alphabet listen until real bundled playback starts
  }

  // ------------------------------------------------------------ progress math --
  function allLetters() {
    if (!S.alphabet) return [];
    var out = [];
    ['vowels', 'marks', 'consonants', 'chillu', 'conjuncts'].forEach(function (g) {
      (S.alphabet[g] || []).forEach(function (item) { out.push({ group: g, item: item }); });
    });
    return out;
  }

  function allWords() {
    if (!S.vocab) return [];
    var out = [];
    S.vocab.decks.forEach(function (d) {
      d.words.forEach(function (w) { out.push({ deck: d.id, word: w }); });
    });
    return out;
  }

  function letterMastery() {
    var all = allLetters();
    var known = all.filter(function (x) { return (S.progress.letters[x.item.letter] || {}).known; }).length;
    return { known: known, total: all.length, pct: all.length ? known / all.length : 0 };
  }

  function vocabMastery() {
    var all = allWords();
    var learned = all.filter(function (x) { return (S.progress.vocab[x.word.word] || 0) >= 2; }).length;
    return { learned: learned, total: all.length, pct: all.length ? learned / all.length : 0 };
  }

  // ----------------------------------------------------------------- helpers --
  function shuffle(list) {
    var a = list.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function sample(list, n, exclude) {
    var pool = Array.from(new Set(list.filter(function (x) { return x !== exclude; })));
    return shuffle(pool).slice(0, n);
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }

  function pct(n) { return Math.round(n * 100) + '%'; }

  // --------------------------------------------------------------- alphabet --
  var GROUP_LABEL = {
    vowels: 'സ്വരങ്ങൾ · Vowels',
    marks: 'അം / അഃ · Marks',
    consonants: 'വ്യഞ്ജനങ്ങൾ · Consonants',
    chillu: 'ചില്ലുകൾ · Chillu',
    conjuncts: 'കൂട്ടക്ഷരങ്ങൾ · Conjuncts'
  };

  function renderAlphabet() {
    var mastery=letterMastery(); $('#letterProgress').value=mastery.known; $('#letterProgressLabel').textContent=mastery.known+' / '+mastery.total+' learned';
    var view = $('#view');
    view.innerHTML = '';

    var tabs = el('div', 'kr-tabs');
    Object.keys(GROUP_LABEL).forEach(function (g) {
      var b = el('button', 'kr-tab' + (S.group === g ? ' active' : ''), GROUP_LABEL[g]);
      b.type = 'button';
      b.addEventListener('click', function () { stopAudio(); $('#detail').hidden = true; S.group = g; renderAlphabet(); });
      tabs.appendChild(b);
    });
    view.appendChild(tabs);

    var grid = el('div', 'kr-grid');
    (S.alphabet[S.group] || []).forEach(function (item) {
      var known = (S.progress.letters[item.letter] || {}).known;
      var card = el('button', 'kr-letter' + (known ? ' known' : ''));
      card.type = 'button';
      card.appendChild(el('span', 'kr-letter-glyph', item.letter));
      card.appendChild(el('span', 'kr-letter-roman', item.roman));
      if (item.example) card.appendChild(el('span', 'kr-letter-word', item.example));
      card.addEventListener('click', function () { openLetter(item); });
      grid.appendChild(card);
    });
    view.appendChild(grid);

    view.appendChild(el('p', 'kr-note',
      'Every script item has a bundled synthetic Malayalam clip (Sarvam TTS; native review pending). '
      + 'Vocabulary speech requires an installed on-device Malayalam voice.'));
  }

  function openLetter(item) {
    stopAudio();
    var panel = $('#detail');
    panel.innerHTML = '';
    panel.hidden = false;

    var head = el('div', 'kr-detail-head');
    head.appendChild(el('div', 'kr-detail-glyph', item.letter));
    var meta = el('div', 'kr-detail-meta');
    meta.appendChild(el('strong', null, item.roman));
    if (item.example) {
      meta.appendChild(el('div', 'kr-detail-example', item.example + ' — ' + item.exampleRoman));
      meta.appendChild(el('div', 'kr-detail-meaning', item.meaning));
    }
    if (item.note) meta.appendChild(el('div', 'kr-detail-note', item.note));
    head.appendChild(meta);
    panel.appendChild(head);

    var actions = el('div', 'kr-detail-actions');
    var say = el('button', 'kr-btn', '🔊 Hear it');
    say.type = 'button';
    say.addEventListener('click', async function () {
      // recorded clip for this letter (lesson-data/audio/<group>-<index>.mp3); the
      // browser voice is the fallback for words outside the alphabet
      var spoken = await speak(item.example || item.letter, item.clipKey);
      if (spoken) {
        var rec = S.progress.letters[item.letter] || { heard: 0, known: false };
        rec.heard = (rec.heard || 0) + 1;
        S.progress.letters[item.letter] = rec;
        saveProgress();
      }
    });
    actions.appendChild(say);

    var knownBtn = el('button', 'kr-btn kr-btn-primary',
      (S.progress.letters[item.letter] || {}).known ? '✓ Marked as learned' : 'Mark as learned');
    knownBtn.type = 'button';
    knownBtn.addEventListener('click', function () {
      var rec = S.progress.letters[item.letter] || { heard: 0, known: false };
      rec.known = !rec.known;
      S.progress.letters[item.letter] = rec;
      saveProgress();
      knownBtn.textContent = rec.known ? '✓ Marked as learned' : 'Mark as learned';
      renderAlphabet();
    });
    actions.appendChild(knownBtn);
    panel.appendChild(actions);
  }

  // ------------------------------------------------------------- vocabulary --
  function renderVocab() {
    var view = $('#view');
    view.innerHTML = '';

    var decks = el('div', 'kr-tabs');
    S.vocab.decks.forEach(function (d) {
      var b = el('button', 'kr-tab' + (S.deck === d.id ? ' active' : ''));
      b.type = 'button';
      b.appendChild(el('span', null, d.name));
      b.appendChild(el('small', null, d.nameMl));
      b.addEventListener('click', function () { S.deck = d.id; S.card = null; renderVocab(); });
      decks.appendChild(b);
    });
    view.appendChild(decks);

    var deck = S.vocab.decks.filter(function (d) { return d.id === S.deck; })[0];
    if (!deck) return;

    if (!S.card) S.card = deck.words[0].word;
    var word = deck.words.filter(function (w) { return w.word === S.card; })[0] || deck.words[0];

    var cardBox = el('div', 'kr-flash');
    var box = S.progress.vocab[word.word] || 0;
    cardBox.appendChild(el('div', 'kr-flash-word', word.word));
    cardBox.appendChild(el('div', 'kr-flash-roman', word.roman));
    cardBox.appendChild(el('div', 'kr-flash-meaning', word.meaning));
    if (word.note) cardBox.appendChild(el('div', 'kr-flash-note', word.note));
    cardBox.appendChild(el('div', 'kr-flash-box', 'box ' + box + ' of 3'));
    view.appendChild(cardBox);

    var row = el('div', 'kr-detail-actions');
    var say = el('button', 'kr-btn', '🔊 Hear it');
    say.type = 'button';
    say.disabled = false;
    say.addEventListener('click', function () { speak(word.word); });
    row.appendChild(say);

    var again = el('button', 'kr-btn', 'Again');
    again.type = 'button';
    again.addEventListener('click', function () {
      S.progress.vocab[word.word] = Math.max(0, (S.progress.vocab[word.word] || 0) - 1);
      saveProgress();
      nextCard(deck);
    });
    row.appendChild(again);

    var good = el('button', 'kr-btn kr-btn-primary', 'I knew it');
    good.type = 'button';
    good.addEventListener('click', function () {
      S.progress.vocab[word.word] = Math.min(3, (S.progress.vocab[word.word] || 0) + 1);
      saveProgress();
      nextCard(deck);
    });
    row.appendChild(good);
    view.appendChild(row);

    var list = el('div', 'kr-wordlist');
    deck.words.forEach(function (w) {
      var b = el('button', 'kr-wordchip' + (w.word === word.word ? ' active' : ''));
      b.type = 'button';
      b.textContent = w.word;
      b.title = w.roman + ' — ' + w.meaning;
      b.addEventListener('click', function () { S.card = w.word; renderVocab(); });
      list.appendChild(b);
    });
    view.appendChild(list);
  }

  function nextCard(deck) {
    var idx = deck.words.map(function (w) { return w.word; }).indexOf(S.card);
    S.card = deck.words[(idx + 1) % deck.words.length].word;
    renderVocab();
  }

  // ------------------------------------------------------------------- quiz --
  function buildQuestions(n) {
    var letters = allLetters();
    var words = allWords();
    var types = ['meaning', 'sound', 'contains', 'manglish'];
    var questions = [];

    var attempts = 0;
    while (questions.length < n && attempts < n * 6) {
      var type = types[attempts % types.length];
      attempts++;
      var q = null;

      if (type === 'meaning' && words.length >= 4) {
        var target = words[Math.floor(Math.random() * words.length)].word;
        var options = [target.meaning].concat(
          sample(words.map(function (w) { return w.word.meaning; }), 3, target.meaning));
        q = { type: type, prompt: 'What does ' + target.word + ' mean?', options: shuffle(options),
              answer: target.meaning, id: target.word };
      } else if (type === 'sound' && letters.length >= 4) {
        var L = letters[Math.floor(Math.random() * letters.length)].item;
        var opts = [L.roman].concat(sample(letters.map(function (x) { return x.item.roman; }), 3, L.roman));
        q = { type: type, prompt: 'Choose the romanisation of this script item.', options: shuffle(opts),
              answer: L.roman, glyph: L.letter, id: L.letter };
      } else if (type === 'contains' && words.length >= 4) {
        var withExample = letters.filter(function (x) { return x.item.example && x.item.example.includes(x.item.letter); });
        if (!withExample.length) continue;
        var pick = withExample[Math.floor(Math.random() * withExample.length)].item;
        var letter = pick.letter;
        var right = pick.example;
        var wrong = sample(words.map(function (w) { return w.word.word; }).filter(function (w) {
          return !w.includes(letter);
        }), 3, right);
        if (wrong.length < 3) continue;
        q = { type: type, prompt: 'Which word contains ' + letter + '?', options: shuffle([right].concat(wrong)),
              answer: right, id: letter };
      } else if (type === 'manglish' && window.Manglish) {
        var phrases = [
          ['nandi', 'നന്ദി'], ['njan innu varam', 'ഞാൻ ഇന്ന് വരാം'],
          ['sheriyanu', 'ശരിയാണ്'], ['vellam', 'വെള്ളം'], ['veetil', 'വീട്ടിൽ'],
          ['keralathil mazha', 'കേരളത്തിൽ മഴ'], ['ente veedu', 'എന്റെ വീട്']
        ];
        var pair = phrases[Math.floor(Math.random() * phrases.length)];
        var script = pair[1];
        var others = sample(phrases.map(function (p) { return p[1]; }),
                            3, script);
        q = { type: type, prompt: 'Which is the Malayalam script for "' + pair[0] + '"?',
              options: shuffle([script].concat(others)), answer: script, id: pair[0] };
      }

      if (q && q.options.length >= 2 && q.options.indexOf(q.answer) > -1) questions.push(q);
    }
    return questions;
  }

  function startQuiz() {
    S.quiz = { questions: buildQuestions(8), index: 0, correct: 0, answered: [], done: false };
    renderQuiz();
  }

  function renderQuiz() {
    var view = $('#view');
    view.innerHTML = '';
    if (!S.quiz) { startQuiz(); return; }

    var q = S.quiz;
    if (q.done) {
      var score = q.correct + '/' + q.questions.length;
      view.appendChild(el('h2', 'kr-h2', 'Quiz finished — ' + score));
      view.appendChild(el('p', 'kr-note', 'Accuracy this run: ' + pct(q.correct / Math.max(q.questions.length, 1))));
      var review = el('div', 'kr-review');
      q.answered.forEach(function (a) {
        var row = el('div', 'kr-review-row ' + (a.ok ? 'ok' : 'bad'));
        row.appendChild(el('span', 'kr-review-mark', a.ok ? '✓' : '✗'));
        row.appendChild(el('span', null, a.prompt));
        row.appendChild(el('span', 'kr-review-answer', a.ok ? a.answer : a.answer + '  (you said ' + a.given + ')'));
        review.appendChild(row);
      });
      view.appendChild(review);
      var again = el('button', 'kr-btn kr-btn-primary', 'Another quiz');
      again.type = 'button';
      again.addEventListener('click', startQuiz);
      view.appendChild(again);
      return;
    }

    var current = q.questions[q.index];
    var bar = el('div', 'kr-quizbar');
    bar.appendChild(el('span', null, 'Question ' + (q.index + 1) + ' of ' + q.questions.length));
    bar.appendChild(el('span', null, q.correct + ' correct'));
    view.appendChild(bar);
    var progress=el('progress','kr-quiz-progress'); progress.max=q.questions.length; progress.value=q.index; progress.setAttribute('aria-label','Quiz progress');view.appendChild(progress);

    view.appendChild(el('h2', 'kr-h2', current.prompt));
    if (current.glyph) view.appendChild(el('div', 'kr-quiz-glyph', current.glyph));

    var opts = el('div', 'kr-options');
    var answered=q.answered[q.index];
    current.options.forEach(function (opt) {
      var b = el('button', 'kr-option', opt);
      b.type = 'button';
      if(answered){b.disabled=true;if(opt===current.answer)b.classList.add('kr-option-correct');else if(opt===answered.given)b.classList.add('kr-option-wrong');}
      b.addEventListener('click', function () {
        if(q.answered[q.index])return;
        var ok = opt === current.answer;
        if (ok) q.correct++;
        q.answered.push({ prompt: current.prompt, given: opt, answer: current.answer, ok: ok });
        S.progress.quiz.asked++;
        if (ok) S.progress.quiz.correct++;
        var byType = S.progress.quiz.byType[current.type] || { asked: 0, correct: 0 };
        byType.asked++;
        if (ok) byType.correct++;
        S.progress.quiz.byType[current.type] = byType;
        saveProgress();
        renderQuiz();
      });
      opts.appendChild(b);
    });
    view.appendChild(opts);
    if(answered){
      var feedback=el('div','kr-feedback '+(answered.ok?'ok':'bad'));
      feedback.appendChild(el('strong',null,answered.ok?'ശരിയാണ്! Correct!':'Try again next time'));
      feedback.appendChild(el('p',null,'Answer: '+current.answer));
      var next=el('button','kr-btn kr-btn-primary',q.index===q.questions.length-1?'Finish quiz':'Next Question →');next.type='button';
      next.addEventListener('click',function(){q.index++;if(q.index>=q.questions.length)q.done=true;renderQuiz();});feedback.appendChild(next);view.appendChild(feedback);
    }
  }

  // --------------------------------------------------------------- manglish --
  function renderManglish() {
    var view = $('#view');
    view.innerHTML = '';

    view.appendChild(el('h2', 'kr-h2', 'Manglish → മലയാളം'));
    view.appendChild(el('p', 'kr-note',
      'Type Malayalam in Latin letters. The same rule table the training pipeline uses converts it — '
      + 'common words are exact, rare ones are approximate.'));

    var input = el('textarea', 'kr-textarea');
    input.placeholder = 'njan innu veetil varam';
    input.rows = 3;
    var out = el('div', 'kr-translit-out');
    out.textContent = '—';

    input.addEventListener('input', function () {
      var v = input.value.trim();
      out.textContent = v ? window.Manglish.transliterate(v) : '—';
    });

    view.appendChild(input);
    view.appendChild(out);

    var actions = el('div', 'kr-detail-actions');
    var say = el('button', 'kr-btn', '🔊 Hear the result');
    say.type = 'button';
    say.disabled = false;
    say.addEventListener('click', function () { if (out.textContent !== '—') speak(out.textContent); });
    actions.appendChild(say);
    view.appendChild(actions);

    var examples = el('div', 'kr-examples');
    [['nandi', 'നന്ദി'], ['njan innu varam', 'ഞാൻ ഇന്ന് വരാം'], ['keralathil mazha peyyunnu', 'കേരളത്തിൽ മഴ പെയ്യുന്നു']]
      .forEach(function (pair) {
        var b = el('button', 'kr-wordchip', pair[0]);
        b.type = 'button';
        b.addEventListener('click', function () {
          input.value = pair[0];
          out.textContent = window.Manglish.transliterate(pair[0]);
        });
        examples.appendChild(b);
      });
    view.appendChild(examples);
  }

  // --------------------------------------------------------------- progress --
  function renderProgress() {
    var view = $('#view');
    view.innerHTML = '';

    var lm = letterMastery();
    var vm = vocabMastery();
    var quiz = S.progress.quiz;
    var accuracy = quiz.asked ? quiz.correct / quiz.asked : 0;

    var cards = el('div', 'kr-stats');
    function stat(label, value, sub) {
      var c = el('div', 'kr-stat');
      c.appendChild(el('div', 'kr-stat-value', value));
      c.appendChild(el('div', 'kr-stat-label', label));
      if (sub) c.appendChild(el('div', 'kr-stat-sub', sub));
      cards.appendChild(c);
    }
    stat('Letters learned', lm.known + '/' + lm.total, pct(lm.pct));
    stat('Words learned', vm.learned + '/' + vm.total, pct(vm.pct));
    stat('Quiz accuracy', pct(accuracy), quiz.asked + ' answered');
    stat('Day streak', String(S.progress.streak || 0), (S.progress.days || []).length + ' days seen');
    view.appendChild(cards);

    var types = Object.keys(S.progress.quiz.byType || {});
    if (types.length) {
      view.appendChild(el('h3', 'kr-h3', 'By question type'));
      var table = el('table', 'kr-table');
      var head = el('tr');
      ['type', 'asked', 'correct', 'accuracy'].forEach(function (h) { head.appendChild(el('th', null, h)); });
      table.appendChild(head);
      types.forEach(function (t) {
        var d = S.progress.quiz.byType[t];
        var tr = el('tr');
        tr.appendChild(el('td', null, t));
        tr.appendChild(el('td', null, String(d.asked)));
        tr.appendChild(el('td', null, String(d.correct)));
        tr.appendChild(el('td', null, d.asked ? pct(d.correct / d.asked) : '—'));
        table.appendChild(tr);
      });
      view.appendChild(table);
    }

    var actions = el('div', 'kr-detail-actions');
    var exportBtn = el('button', 'kr-btn', 'Export progress');
    exportBtn.type = 'button';
    exportBtn.addEventListener('click', function () {
      var blob = new Blob([JSON.stringify(S.progress, null, 2)], { type: 'application/json' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'kerallm-learn-progress.json';
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    });
    actions.appendChild(exportBtn);

    var reset = el('button', 'kr-btn kr-btn-danger', 'Reset progress');
    reset.type = 'button';
    reset.addEventListener('click', function () {
      if (!window.confirm('Reset all KeraLearn progress on this device?')) return;
      S.progress = { letters: {}, vocab: {}, quiz: { asked: 0, correct: 0, byType: {} },
                     manglish: { asked: 0, correct: 0 }, days: [], streak: 0 };
      saveProgress();
      renderStreak();
      renderProgress();
    });
    actions.appendChild(reset);
    view.appendChild(actions);

    view.appendChild(el('p', 'kr-note',
      'Progress is stored in this browser only. Nothing is uploaded, and there is no account.'));
  }

  // ------------------------------------------------------------------ shell --
  var SCREENS = [
    ['alphabet', 'അക്ഷരമാല', 'Alphabet'],
    ['vocab', 'പദാവലി', 'Vocabulary'],
    ['quiz', 'പരീക്ഷ', 'Quiz'],
    ['manglish', 'മാംഗ്ലീഷ്', 'Manglish'],
    ['progress', 'പുരോഗതി', 'Progress']
  ];

  function renderStreak() {
    var el = document.getElementById('streak');
    if (!el) return;
    var n = S.progress.streak || 0;
    el.textContent = n > 1 ? '🔥 ' + n + '-day streak' : (n === 1 ? '🔥 day 1' : '');
  }

  function renderNav() {
    renderStreak();
    var nav = $('#nav');
    nav.innerHTML = '';
    SCREENS.forEach(function (s) {
      var b = el('button', 'kr-nav-btn' + (S.screen === s[0] ? ' active' : ''));
      b.type = 'button';
      b.appendChild(el('span', 'kr-nav-ml', s[1]));
      b.appendChild(el('span', 'kr-nav-en', s[2]));
      b.addEventListener('click', function () { go(s[0]); });
      nav.appendChild(b);
    });
  }

  function go(screen) {
    stopAudio();
    S.screen = screen;
    $('.kr-lesson-progress').hidden=screen!=='alphabet';
    $('#detail').hidden = true;
    $('#detail').innerHTML = '';        // stale panel would otherwise stay in the DOM
    renderNav();
    if (screen === 'alphabet') renderAlphabet();
    else if (screen === 'vocab') renderVocab();
    else if (screen === 'quiz') { S.quiz = null; renderQuiz(); }
    else if (screen === 'manglish') renderManglish();
    else renderProgress();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function runSelfTests() {
    var results = [];
    if (window.Manglish) results = results.concat(window.Manglish.selfTest());

    var letters = allLetters();
    results.push({ name: 'alphabet loaded (' + letters.length + ' items)', ok: letters.length === 78 });
    results.push({ name: 'vocabulary loaded (' + allWords().length + ' words)', ok: allWords().length >= 40 });

    var dup = {};
    var dupes = 0;
    letters.forEach(function (x) {
      if (dup[x.item.letter]) dupes++;
      dup[x.item.letter] = true;
    });
    results.push({ name: 'no duplicate letters', ok: dupes === 0 });

    var badExamples = letters.filter(function (x) {
      return x.item.example && x.item.example.indexOf(x.item.letter) === -1;
    });
    results.push({ name: 'every example contains its letter', ok: badExamples.length === 0,
                   detail: badExamples.map(function (b) { return b.item.letter; }).join(' ') });

    var q = buildQuestions(8);
    results.push({ name: 'quiz generates questions', ok: q.length === 8 && new Set(q.map(function(x){return x.type;})).size === 4, detail: q.length + ' questions' });
    results.push({ name: 'every question has its answer among the options',
                   ok: q.every(function (x) { return x.options.filter(function(v){return v===x.answer;}).length === 1 && new Set(x.options).size === x.options.length; }) });

    return results;
  }

  function renderSelfTests() {
    var box = $('#selftest');
    if (!box) return;
    var results = runSelfTests();
    var failed = results.filter(function (r) { return !r.ok; });
    box.className = 'kr-selftest ' + (failed.length ? 'bad' : 'ok');
    box.textContent = failed.length
      ? 'self-test: ' + failed.length + ' FAILED — ' + failed.map(function (f) { return f.name; }).join('; ')
      : 'self-test: ' + results.length + '/' + results.length + ' passed';
  }

  function boot() {
    loadProgress();
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/kerallm-sw.js',{scope:'/'}).catch(function(){ status('Offline caching unavailable.'); });
    Promise.all([
      fetch('lesson-data/alphabet.json').then(function (r) { return r.json(); }),
      fetch('lesson-data/vocab.json').then(function (r) { return r.json(); })
    ]).then(function (res) {
      S.alphabet = res[0];
      S.vocab = res[1];
      renderNav();
      var initial = location.hash.slice(1);
      go(SCREENS.some(function(s){return s[0]===initial;}) ? initial : 'alphabet');
      renderSelfTests();
      if ('speechSynthesis' in window) {
        pickVoice();
        window.speechSynthesis.addEventListener('voiceschanged', function () {
          pickVoice();
          renderSelfTests();
        });
      }
    }).catch(function (err) {
      $('#view').innerHTML = '';
      $('#view').appendChild(el('p', 'kr-note', 'Could not load the lesson data: ' + err.message));
    });
  }

  document.addEventListener('DOMContentLoaded', boot);
  window.KeraLearn = { state: S, go: go, selfTests: runSelfTests, transliterate: function (t) { return window.Manglish.transliterate(t); } };
})();
