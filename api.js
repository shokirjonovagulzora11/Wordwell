// Wordwell API client (Person 3). One place for every call in docs/api.md.
// Usage in app code:  const {plan, reading} = await api.startPlan('homework', 'Psychology');

const API_BASE = (window.WORDWELL_API || '') + '/api';

function currentUserId() {
  try { return localStorage.getItem('wordwell-user-id'); } catch (e) { return null; }
}

function setCurrentUserId(id) {
  try { localStorage.setItem('wordwell-user-id', id); } catch (e) {}
}

async function request(method, path, body) {
  const headers = { 'Content-Type': 'application/json' };
  const uid = currentUserId();
  if (uid) headers['X-User-Id'] = uid;
  let res;
  try {
    res = await fetch(API_BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch (e) {
    throw new Error('Cannot reach the server. Is the backend running?');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

const q = params => '?' + new URLSearchParams(params).toString();

const api = {
  // users
  users: () => request('GET', '/users'),
  me: () => request('GET', '/me'),
  setUser: setCurrentUserId,
  userId: currentUserId,

  // vocabulary
  myWords: (filter = 'all') => request('GET', '/me/words' + q({ filter })),
  addWord: lemma => request('POST', '/me/words', { lemma }),

  // reading
  topics: mode => request('GET', '/topics' + q({ mode })),
  startPlan: (mode, topic) => request('POST', '/plans', { mode, topic }),
  currentPlan: () => request('GET', '/plans/current'),
  endPlan: () => request('DELETE', '/plans/current'),
  reading: (id, planId) => request('GET', `/readings/${encodeURIComponent(id)}` + (planId ? q({ plan_id: planId }) : '')),
  finishReading: (id, planId, rating = null) => request('POST', `/readings/${encodeURIComponent(id)}/finish`, { plan_id: planId, rating }),

  // glosses
  gloss: (readingId, paragraph, start) => request('GET', '/gloss' + q({ reading_id: readingId, paragraph, start })),
  lookup: (readingId, paragraph, word) => request('POST', '/lookups', { reading_id: readingId, paragraph, word }),

  // quiz
  buildQuiz: planId => request('POST', `/plans/${planId}/quiz`),
  answer: (itemId, answer) => request('POST', `/quiz-items/${itemId}/answer`, { answer }),
  completeQuiz: quizId => request('POST', `/quizzes/${quizId}/complete`),

  // teacher
  assignWords: (classId, words) => request('POST', `/classes/${classId}/words`, { words }),
  classStudents: classId => request('GET', `/classes/${classId}/students`),
  studentDetail: (classId, studentId) => request('GET', `/classes/${classId}/students/${studentId}`),
  leaderboard: (classId, period = 'weekly') => request('GET', `/classes/${classId}/leaderboard` + q({ period })),

  // demo
  timeTravel: days => request('POST', '/demo/time-travel', { days }),
  resetDemo: () => request('POST', '/demo/reset'),
};

// Turn a reading's paragraph + spans into HTML with highlighted focus words.
// Every other word is wrapped too, so a tap on any word can call api.lookup().
function renderParagraph(text, paragraphIndex, spans, esc) {
  const own = spans.filter(s => s.paragraph === paragraphIndex).sort((a, b) => a.start - b.start);
  const wrapPlain = t => t.replace(/[A-Za-z][A-Za-z'’-]*/g,
    w => `<span class="regular-word" data-word="${esc(w.toLowerCase())}" data-p="${paragraphIndex}">${esc(w)}</span>`);
  let html = '', last = 0;
  for (const s of own) {
    html += wrapPlain(text.slice(last, s.start));
    html += `<span class="gloss-word" tabindex="0" role="button" data-word="${esc(s.lemma)}" data-p="${paragraphIndex}" data-start="${s.start}"><span class="g-word">${esc(text.slice(s.start, s.end))}</span></span>`;
    last = s.end;
  }
  return html + wrapPlain(text.slice(last));
}

window.api = api;
window.renderParagraph = renderParagraph;
