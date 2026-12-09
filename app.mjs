import { easternDate, validDate } from './date.mjs';
import { slots, dayCall, rideLines, clockET } from './weather.mjs';

const $ = id => document.getElementById(id);
const DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const KIND = { lift: ['Strength', '--lift'], ride: ['Easy ride', '--ride'], intervals: ['Intervals', '--hiit'], rest: ['Recovery', '--rest'] };
const store = {
  get(k, d) { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch {} },
};

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k === 'style') n.style.cssText = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v);
  }
  for (const k of kids.flat(Infinity)) if (k != null && k !== false) n.append(k);
  return n;
}

const toUTC = s => new Date(s + 'T12:00:00Z');
const addDays = (s, n) => new Date(toUTC(s).getTime() + n * 864e5).toISOString().slice(0, 10);
const shortDate = s => toUTC(s).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
const mmss = t => `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`;
const hm = m => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;

export function weekFor(date, start, weeks) {
  const days = Math.floor((toUTC(date) - toUTC(start)) / 864e5);
  const real = days < 0 ? 1 : Math.floor(days / 7) + 1;
  const file = Math.min(real, weeks);
  const dayIndex = ((days % 7) + 7) % 7;
  return { real, file, dayIndex, before: days < 0 };
}

let meta, loc = store.get('loc', 'home'), view = 'today', timerId, current, currentWeek, currentDay;
const cache = {};

async function loadWeek(n) {
  if (!cache[n]) {
    const r = await fetch(`./weeks/week-${String(n).padStart(2, '0')}.json`);
    if (!r.ok) throw new Error('week unavailable');
    cache[n] = await r.json();
  }
  return cache[n];
}

function startTimer(seconds) {
  clearInterval(timerId);
  const t = $('timer');
  let left = seconds;
  const show = () => { t.textContent = `Rest ${mmss(left)} · tap to stop`; };
  t.classList.add('on'); show();
  timerId = setInterval(() => {
    left -= 1;
    if (left <= 0) { clearInterval(timerId); t.textContent = 'Rest done · next set'; if (navigator.vibrate) navigator.vibrate([200, 100, 200]); setTimeout(() => t.classList.remove('on'), 4000); return; }
    show();
  }, 1000);
}

/* ---------- Video: thumbnail first, player only on tap ---------- */
const ytWatch = v => `https://www.youtube.com/watch?v=${v.yt}${v.t ? `&t=${v.t}s` : ''}`;
const player = v => el('iframe', { class: 'frame', src: `https://www.youtube-nocookie.com/embed/${v.yt}?start=${v.t || 0}&autoplay=1&rel=0&playsinline=1`,
  title: v.title, allow: 'autoplay; encrypted-media; picture-in-picture', allowfullscreen: '' });
function media(v) {
  if (!v) return null;
  if (!v.yt) return el('a', { class: 'guide', href: v.url, target: '_blank', rel: 'noopener' }, el('i', {}, 'Aa'),
    el('div', {}, el('b', {}, v.title), el('span', {}, `${v.by} · step-by-step guide`)));
  const img = el('img', { src: `https://i.ytimg.com/vi/${v.yt}/mqdefault.jpg`, alt: '', loading: 'lazy' });
  img.addEventListener('error', () => img.remove());
  const btn = el('button', { type: 'button', class: 'video', 'aria-label': `Play video: ${v.title}` }, img, el('span', { class: 'pl' }),
    el('span', { class: 'cap' }, el('b', {}, v.title), [v.by, v.t ? `jumps to ${mmss(v.t)}` : ''].filter(Boolean).join(' · ')));
  btn.addEventListener('click', () => btn.replaceWith(player(v)));
  return el('div', {}, btn, el('div', { class: 'vlink' }, el('a', { href: ytWatch(v), target: '_blank', rel: 'noopener' }, 'Open in YouTube')));
}
function miniMedia(v) {
  if (!v) return null;
  if (!v.yt) return el('a', { class: 'chipbtn', href: v.url, target: '_blank', rel: 'noopener' }, `${v.by} guide`);
  const b = el('button', { type: 'button', class: 'chipbtn' }, `Watch${v.t ? ` from ${mmss(v.t)}` : ''}${v.by ? ` · ${v.by}` : ''}`);
  b.addEventListener('click', () => b.replaceWith(player(v)));
  return b;
}
/* ---------- Moving demos and pictures (from Codex's Workout Hub) ---------- */
// A loop loads only when it scrolls into view, plays silently, and pauses when off screen.
const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(e => {
  const v = e.target;
  if (e.isIntersecting) { if (!v.getAttribute('src')) v.src = v.dataset.src; v.play().catch(() => {}); } else v.pause();
}), { rootMargin: '150px' }) : null;
function loop(c, onFail) {
  if (!c) return null;
  const v = el('video', { class: 'loop', loop: '', playsinline: '', 'webkit-playsinline': '', preload: 'none', 'data-src': c.src, 'aria-label': `Moving demo by ${c.by}` });
  v.muted = true; v.defaultMuted = true; v.setAttribute('muted', '');
  const fig = el('figure', { class: 'fig' }, v, el('figcaption', {}, `Moving demo · ${c.by}`, c.note ? ` · ${c.note}` : ''));
  v.addEventListener('error', () => { if (onFail) onFail(); else fig.replaceChildren(el('figcaption', {}, 'The moving demo did not load. Use the coach video.')); });
  if (io) io.observe(v); else { v.src = c.src; v.autoplay = true; }
  return fig;
}
function still(p, cls = 'fig') {
  if (!p) return null;
  return el('figure', { class: cls }, el('img', { src: p.src, alt: p.cap, loading: 'lazy' }), el('figcaption', {}, p.cap, p.note ? ` · ${p.note}` : ''));
}
const evidence = list => (list || []).map(e => el('p', { class: 'ev' }, e.text, e.url ? [' ', el('a', { href: e.url, target: '_blank', rel: 'noopener' }, 'Source')] : null));

/* ---------- Progress ---------- */
function updateProgress() {
  const all = [...document.querySelectorAll('#main [data-step]')];
  const on = all.filter(b => b.getAttribute('aria-pressed') === 'true').length;
  const pct = all.length ? Math.round(on / all.length * 100) : 0;
  document.querySelector('#ring .fg').style.strokeDashoffset = String(213.6 * (1 - pct / 100));
  $('pct').textContent = `${pct}%`;
  document.querySelectorAll('#main .node').forEach(n => {
    const s = [...n.querySelectorAll('[data-step]')];
    n.classList.toggle('done', s.length > 0 && s.every(b => b.getAttribute('aria-pressed') === 'true'));
    const c = n.querySelector('.cnt');
    if (c && s.length) c.textContent = `${s.filter(b => b.getAttribute('aria-pressed') === 'true').length}/${s.length}`;
  });
}
function toggle(key, label, onOn, cls = 'chk', text = '') {
  const b = el('button', { type: 'button', class: cls, 'data-step': '', 'aria-pressed': store.get(key, 'false'), 'aria-label': label }, text);
  b.addEventListener('click', () => {
    const on = b.getAttribute('aria-pressed') !== 'true';
    b.setAttribute('aria-pressed', String(on)); store.set(key, String(on));
    if (on && onOn) onOn();
    updateProgress();
  });
  return b;
}

/* ---------- Building blocks ---------- */
function node(n, clock, title, kids, open = true) {
  return el('div', { class: 'node' }, el('span', { class: 'dot', 'aria-hidden': 'true' }, String(n)),
    clock ? el('div', { class: 'clock' }, clock) : null,
    el('details', Object.assign({ class: 'block' }, open ? { open: '' } : {}), el('summary', {}, el('h2', {}, title), el('span', { class: 'cnt' })),
      el('div', { class: 'body' }, kids)));
}
function moveRow(x, key) {
  const where = x.home ? (loc === 'gym' ? x.gym : x.home) : '';
  return el('div', { class: 'row' }, toggle(key, `${x.name} done`),
    el('div', {}, el('div', {}, el('span', { class: 'nm' }, x.name), el('span', { class: 'ds' }, `  ${x.dose}`)),
      el('p', {}, x.cue),
      where && where !== 'Floor.' ? el('p', { class: 'ds' }, where) : null,
      x.why ? el('p', { class: 'why-s' }, x.why) : null,
      x.pic ? still(x.pic, 'fig small') : null,
      el('div', { class: 'chips' }, x.clip ? loopChip(x.clip) : null, miniMedia(x.video))));
}
function loopChip(c) {
  const b = el('button', { type: 'button', class: 'chipbtn' }, 'Moving demo');
  b.addEventListener('click', () => b.replaceWith(loop(c)));
  return b;
}

/* ---------- One look for every move: demo, start-to-finish photos, full video ---------- */
function fullLink(v) {
  if (!v) return null;
  const href = v.yt ? ytWatch(v) : v.url;
  return el('a', { class: 'vfull', href, target: '_blank', rel: 'noopener' },
    el('b', {}, v.yt ? 'Watch the full video' : /youtube\.com\/results/.test(v.url) ? 'Find the full video on YouTube' : 'Read the full guide'),
    el('span', {}, [v.title, v.by, v.t ? `starts at ${mmss(v.t)}` : ''].filter(Boolean).join(' · ')));
}
// Moves that need no demo: riding, walking, breathing, and the ramp-up sets of the first lift.
const NO_MEDIA = /^(Easy spin|Easy walk|Walk in the morning|Physiological sighs|First lift)/;
function mediaBlock(x, g, isLift = false) {
  if (NO_MEDIA.test(x.name)) return null;
  const c = g ? (x.gymClip || x.clip) : x.clip;
  const homeOnly = g && !x.gymClip && x.clip;
  const v = g && x.gymVideo ? x.gymVideo : x.video;
  const gaps = [];
  const parts = [];
  if (c) parts.push(loop(homeOnly ? { ...c, note: 'home version' } : c, () => { box.querySelector('.fig')?.remove(); addGap('Demo missing'); }));
  else gaps.push('Demo missing');
  if (x.pic) parts.push(still(g ? { ...x.pic, note: 'home version' } : x.pic, 'fig strip'));
  else gaps.push('Photos missing');
  if (!v && isLift) gaps.push('Full video missing');
  const gapBox = el('div', { class: 'missing' });
  const paintGaps = () => {
    gapBox.replaceChildren(...gaps.map(t => el('b', {}, t)), el('span', {}, !c && !x.pic && !v ? 'Follow the cue above.' : v && !c ? 'Use the full video below.' : ''));
    gapBox.hidden = !gaps.length;
  };
  const addGap = t => { if (!gaps.includes(t)) gaps.unshift(t); paintGaps(); };
  paintGaps();
  const box = el('div', { class: 'media' }, gapBox, parts, fullLink(v));
  return box;
}

function liftTile(ex, i, date) {
  const gym = loc === 'gym';
  let other = false;
  const where = el('div', { class: 'where' });
  const vid = el('div', {});
  const repl = el('p', { class: 'repl' });
  const swap = el('button', { type: 'button', class: 'swap' });
  const paint = () => {
    const g = gym !== other;
    where.replaceChildren(el('span', { class: 'lab' }, g ? 'Gym' : 'Home'), el('span', {}, g ? ex.gym : ex.home));
    repl.replaceChildren(...(g ? [] : [el('b', {}, 'Replaces at the gym: '), ex.gym]));
    repl.hidden = g;
    vid.replaceChildren(mediaBlock(ex, g, true));
    swap.textContent = other ? 'Back' : (gym ? 'See the home version' : 'See the gym version');
  };
  swap.addEventListener('click', () => { other = !other; paint(); });
  paint();
  const wkey = `wt:${ex.name}`;
  const wt = el('input', { class: 'wt', type: 'text', inputmode: 'decimal', placeholder: 'Weight', 'aria-label': `${ex.name} weight`, value: store.get(wkey, '') });
  wt.addEventListener('change', () => store.set(wkey, wt.value.trim()));
  const sets = el('div', { class: 'sets' });
  const n = setCount(ex, date);
  for (let s = 1; s <= n; s++) sets.append(toggle(`set:${date}:${i}:${s}`, `${ex.name} set ${s} done`, () => ex.rest && startTimer(ex.rest), 'set', String(s)));
  sets.append(wt);
  return el('div', { class: 'lift' },
    el('div', { class: 'lh' }, el('span', { class: 'num' }, String(i + 1).padStart(2, '0')), el('h3', {}, ex.name), el('span', { class: 'dose' }, `${setCount(ex, date)}×${ex.reps}`)),
    el('div', { class: 'lmeta' }, `Rest ${ex.rest >= 120 ? ex.rest / 60 + ' min' : ex.rest + ' sec'} · ticking a set starts the timer · ${ex.source}`),
    vid, where, repl, swap,
    ex.noGear ? el('p', { class: 'nogear' }, ex.noGear) : null,
    el('p', { class: 'why' }, ex.why),
    sets,
    el('details', { class: 'more' }, el('summary', {}, 'How to do it'),
      el('dl', {}, el('dt', {}, 'Set up'), el('dd', {}, ex.setup), el('dt', {}, 'Move'), el('dd', {}, el('ol', {}, ex.steps.map(s => el('li', {}, s)))),
        el('dt', {}, 'Avoid'), el('dd', {}, ex.avoid))),
    el('details', { class: 'more' }, el('summary', {}, 'Progress and evidence'),
      el('dl', {}, el('dt', {}, 'Progress'), el('dd', {}, ex.progress), el('dt', {}, 'Evidence'), el('dd', {}, evidence(ex.evidence)),
        ex.limits ? [el('dt', {}, 'Limits'), el('dd', {}, ex.limits)] : null),
      el('p', { class: 'src' }, el('a', { href: ex.demo, target: '_blank', rel: 'noopener' }, `More ${ex.source.split(' · ')[0]} videos`))));
}

// Warm-up and cool-down moves get the same tile as the lifts: number, demo, photos, full video, one tick.
function moveTile(x, key, i, firstLift) {
  const g = loc === 'gym';
  const ramp = /^First lift/.test(x.name);
  const where = g ? x.gym : x.home;
  return el('div', { class: 'lift mv' },
    el('div', { class: 'lh' }, el('span', { class: 'num' }, String(i).padStart(2, '0')), el('h3', {}, x.name), toggle(key, `${x.name} done`)),
    el('div', { class: 'lmeta' }, `${x.dose} · ${x.source}`),
    el('p', { class: 'why', style: 'margin-top:0' }, x.cue),
    where && !/^Floor\.?$/.test(where) ? el('div', { class: 'where' }, el('span', { class: 'lab' }, g ? 'Gym' : 'Home'), el('span', {}, where)) : null,
    ramp ? el('p', { class: 'ds' }, `Same move as lift 1 below${firstLift ? ` (${firstLift})` : ''}: its demo and photos are there.`) : mediaBlock(x, g),
    x.why ? el('p', { class: 'why-s' }, x.why) : null);
}

// Readiness: "so-so" drops one set from each lift (never below 1), as in Codex's hub.
const readyOf = date => store.get(`ready:${date}`, '');
const setCount = (ex, date) => readyOf(date) === 'yellow' ? Math.max(1, ex.sets - 1) : ex.sets;

function readyNode(n, day) {
  const R = meta.readiness, key = `ready:${day.date}`;
  const bar = el('div', { class: 'rd', role: 'group', 'aria-label': 'How do you feel today' });
  const out = el('p', { class: 'rd-out' });
  const v = readyOf(day.date);
  for (const k of ['green', 'yellow', 'red']) {
    const b = el('button', { type: 'button', class: `rb ${k}`, 'aria-pressed': String(v === k) }, R[k].label);
    b.addEventListener('click', () => { store.set(key, k); paintView(); });
    bar.append(b);
  }
  out.textContent = v ? R[v].text : 'Pick one before you start. It sets today\'s dose.';
  return node(n, 'FIRST · 30 SEC', 'How do you feel?', [bar, out], !v || v !== 'green');
}

function mindNode(n, day) {
  const m = day.mental;
  if (!m) return null;
  return node(n, 'AFTER · 3–5 MIN', 'Mind', [still({ src: 'img/mind.jpg', cap: 'Sit tall, feet down, hands on the thighs' }, 'fig small'),
    el('p', {}, el('a', { href: m.url, target: '_blank', rel: 'noopener' }, m.name), ` · ${m.dose}`),
    el('p', { class: 'lead' }, 'Breathe normally. When your mind wanders, notice it and come back to the breath. That return is the practice.')], false);
}

function stretchNode(n, day, open) {
  return node(n, 'ANY TIME TODAY · 10 MIN', 'Longevity stretch', [
    el('p', { class: 'lead' }, 'The short list every movement coach agrees on: hips, hamstrings, ankles, upper back, shoulders, balance. Evening works well.'),
    meta.stretch.map((x, i) => moveRow(x, `st:${day.date}:${i}`))], open);
}

function coolNode(n, clock, day, c = day.cooldown, tag = '') {
  return node(n, clock, `Cool-down · ${c.minutes} min`, [el('p', { class: 'lead' }, c.goal), c.items.map((x, i) => moveTile(x, `cd:${day.date}:${tag}${i}`, i + 1))]);
}

function logText(day) {
  const r = readyOf(day.date);
  return logCore(day) + (r ? ` Felt: ${meta.readiness[r].label.toLowerCase()}.` : '');
}
function logCore(day) {
  const d = `${day.weekday.slice(0, 3)} ${shortDate(day.date)}`;
  if (day.kind !== 'lift') return `Done: ${day.title}, ${d}${day.kind === 'rest' ? '' : `, ${day.minutes} min`}.`;
  const parts = day.lifts.map((ex, i) => {
    const done = [...Array(setCount(ex, day.date))].filter((_, s) => store.get(`set:${day.date}:${i}:${s + 1}`, 'false') === 'true').length;
    const w = store.get(`wt:${ex.name}`, '');
    return `${ex.name}${w ? ' ' + w : ''}: ${done}/${setCount(ex, day.date)} sets`;
  });
  return `Done: ${day.ride ? `ride ${day.ride.minutes} min + ` : ''}${day.title} (${loc}), ${d}. ${parts.join('; ')}.`;
}
function logNode(n, day) {
  const ta = el('textarea', { class: 'log', readonly: '', 'aria-label': 'Text for Genesis' });
  const btn = el('button', { type: 'button', class: 'btn full' }, 'Copy my summary for Genesis');
  btn.addEventListener('click', async () => {
    ta.value = logText(day);
    try { await navigator.clipboard.writeText(ta.value); btn.textContent = 'Copied. Paste it to Genesis'; }
    catch { ta.select(); btn.textContent = 'Select and copy the text below'; }
    setTimeout(() => { btn.textContent = 'Copy my summary for Genesis'; }, 4000);
  });
  return node(n, 'DONE', 'Tell Genesis', [el('p', { class: 'lead' }, 'One tap copies your ticks and weights. Or just say "done", "skip", or your numbers.'), btn, ta]);
}

/* ---------- Weather: the day's call and the ride panel ----------
   The phone's location is asked for each time the page opens (rounded to about 1 km) and stays
   on this phone. Only Open-Meteo and the National Weather Service see it, to answer the forecast.
   The page never names or draws a route: wind is given for riding north and riding south. */
const LEAVE = { ride: '06:15', intervals: '06:15', rest: '07:00', lift: '07:00' };
const callKind = day => day.ride ? 'ride' : day.kind;
const leaveKey = day => `leave:${callKind(day) === 'rest' || callKind(day) === 'lift' ? 'walk' : 'ride'}`;
const leaveOf = day => store.get(leaveKey(day), LEAVE[callKind(day)]);
function etToMs(date, hhmm) {
  const guess = Date.parse(`${date}T${hhmm}:00Z`);
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
    .formatToParts(guess).map(x => [x.type, x.value]));
  return guess + (guess - Date.parse(`${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}:00Z`));
}
let fc = null, fcAsk = null;
function position() {
  return new Promise(res => {
    const saved = store.get('geo', '');
    const fallback = () => res(saved ? saved.split(',') : null);
    if (!navigator.geolocation) return fallback();
    navigator.geolocation.getCurrentPosition(p => {
      const v = [p.coords.latitude.toFixed(2), p.coords.longitude.toFixed(2)];
      store.set('geo', v.join(',')); res(v);
    }, fallback, { timeout: 10000, maximumAge: 30 * 6e4 });
  });
}
async function forecast(force) {
  if (fc && !force && Date.now() - fc.at < 10 * 6e4) return fc;
  if (fcAsk && !force) return fcAsk;
  fcAsk = (async () => {
    const pos = await position();
    if (!pos) throw new Error('location');
    const [lat, lon] = pos;
    const u = `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}` +
      '&minutely_15=precipitation,weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m,temperature_2m,apparent_temperature' +
      '&hourly=precipitation_probability&daily=sunrise&forecast_minutely_15=40&past_minutely_15=1&forecast_hours=11&forecast_days=1' +
      '&timezone=America%2FNew_York&wind_speed_unit=mph&precipitation_unit=inch&temperature_unit=fahrenheit&timeformat=unixtime';
    const [om, al] = await Promise.all([
      fetch(u).then(r => { if (!r.ok) throw new Error('forecast'); return r.json(); }),
      fetch(`https://api.weather.gov/alerts/active?point=${lat},${lon}`, { headers: { Accept: 'application/geo+json' } }).then(r => r.json()).catch(() => null)]);
    fc = { at: Date.now(), sl: slots(om), alerts: (al?.features || []).map(f => f.properties.event), sunrise: om.daily?.sunrise?.[0] ? om.daily.sunrise[0] * 1000 : null };
    return fc;
  })().finally(() => { fcAsk = null; });
  return fcAsk;
}
const leaveAt = day => Math.max(etToMs(day.date, leaveOf(day)), Date.now());

function planCall(day) {
  if (day.ride) return `Ride ${day.ride.minutes} min in the morning, then ${day.title.split(' · ')[0]} around noon. The weather call shows on the day.`;
  if (day.kind === 'rest') return 'Rest day. Optional mobility and a walk in the morning light.';
  if (day.kind === 'lift') return `${day.title} at home. Weather doesn't change it.`;
  return `${day.title}, ${day.minutes} min. The weather call shows on the day.`;
}
function callCard(day, isToday) {
  const text = el('p', { class: 'callt' }, isToday ? 'Checking the weather where you are…' : planCall(day));
  const box = el('section', { class: 'call', 'aria-live': 'polite' }, el('div', { class: 'kicker' }, isToday ? "Today's call" : 'The plan'), text);
  if (!isToday) return box;
  const t = el('input', { type: 'time', value: leaveOf(day), class: 'date', 'aria-label': callKind(day) === 'rest' || callKind(day) === 'lift' ? 'Walk time' : 'Leaving time' });
  t.addEventListener('change', () => { if (t.value) { store.set(leaveKey(day), t.value); paintView(); } });
  const foot = el('div', { class: 'callf' }, el('span', {}, callKind(day) === 'rest' || callKind(day) === 'lift' ? 'Walk at' : 'Leaving at'), t);
  box.append(foot);
  forecast().then(f => {
    const c = dayCall({ kind: callKind(day) === 'intervals' ? 'ride' : callKind(day), leave: leaveAt(day), sl: f.sl, alerts: f.alerts, sunrise: f.sunrise, minutes: day.ride?.minutes ?? day.minutes });
    if (!c) { text.textContent = planCall(day); return; }
    box.dataset.level = c.level; text.textContent = c.text;
    foot.append(el('span', { class: 'src' }, `Checked ${clockET(f.at)} where you are`));
  }).catch(e => {
    text.textContent = e.message === 'location' ? 'Location is off, so there is no weather call. Allow location for this page, then tap Try again.' : 'The forecast did not load. Check your weather app.';
    const b = el('button', { type: 'button', class: 'chipbtn' }, 'Try again');
    b.addEventListener('click', () => { forecast(true).then(() => paintView()).catch(() => {}); });
    foot.append(b);
  });
  return box;
}

function weatherPanel(box, day, minutes) {
  box.textContent = 'Checking wind, gusts and rain for your ride…';
  forecast().then(f => {
    const r = rideLines({ sl: f.sl, leave: leaveAt(day), minutes, alerts: f.alerts, sunrise: f.sunrise });
    if (!r) { box.textContent = 'The forecast does not reach your ride time yet.'; return; }
    box.classList.toggle('bad', r.level === 'switch');
    box.replaceChildren(el('ul', { class: 'wxl' }, r.lines.map(x => el('li', {}, x))),
      el('p', { class: 'src' }, `Checked ${clockET(f.at)} for ${minutes + 15} min from ${clockET(leaveAt(day))}. Open-Meteo and the National Weather Service.`));
  }).catch(e => { box.textContent = e.message === 'location' ? 'Location is off. Allow it for this page to see wind and rain for your ride.' : 'The forecast did not load. Check your weather app.'; });
}

/* ---------- Ride timer: calls each block of the ride (Codex's v3 ride timeline) ---------- */
const ZONE = { easy: ['--ride', 14, .55], steady: ['--ride', 24, 1], hard: ['--hiit', 40, 1] };
let ride = null;
function beep(times = 1) {
  try {
    const ctx = ride?.ctx; if (!ctx) return;
    for (let i = 0; i < times; i++) {
      const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + i * .35;
      o.frequency.value = 880; g.gain.setValueAtTime(.25, t); g.gain.exponentialRampToValueAtTime(.001, t + .25);
      o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + .26);
    }
  } catch {}
}
function stopRide() {
  if (!ride) return;
  clearInterval(ride.id); ride.lock?.release?.().catch(() => {}); ride.ctx?.close?.().catch(() => {});
  ride = null; $('ridebar').classList.remove('on');
  document.querySelectorAll('.rt li.now').forEach(li => li.classList.remove('now'));
  document.querySelectorAll('[data-ridebtn]').forEach(b => { b.textContent = 'Start ride timer'; });
}
function startRide(day) {
  stopRide();
  const t = day.timeline, t0 = Date.now();
  ride = { id: 0, lock: null, ctx: null, last: -1, date: day.date };
  try { ride.ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch {}
  navigator.wakeLock?.request('screen').then(l => { if (ride) ride.lock = l; }).catch(() => {});
  document.querySelectorAll('[data-ridebtn]').forEach(b => { b.textContent = 'Stop ride timer'; });
  document.querySelectorAll('[data-ridelist]').forEach(d => { d.open = true; });
  const bar = $('ridebar'); bar.classList.add('on');
  const tick = () => {
    const s = Math.floor((Date.now() - t0) / 1000), i = t.findIndex(b => s < b.to * 60);
    if (i < 0) { beep(3); navigator.vibrate?.([300, 150, 300, 150, 300]); stopRide(); return; }
    if (i !== ride.last) {
      if (ride.last >= 0) { beep(t[i].zone === 'hard' ? 2 : 1); navigator.vibrate?.(t[i].zone === 'hard' ? [400, 150, 400] : [250]); }
      ride.last = i;
      document.querySelectorAll('.rt li').forEach(li => li.classList.toggle('now', +li.dataset.i === i));
    }
    const b = t[i], left = b.to * 60 - s;
    bar.style.setProperty('--zc', `var(${ZONE[b.zone][0]})`);
    bar.replaceChildren(el('b', {}, `${b.name} · ${mmss(left)}`), el('span', {}, `${b.effort} · next: ${t[i + 1] ? t[i + 1].name : 'cool-down'} · ${mmss(s)} in`));
  };
  ride.id = setInterval(tick, 1000); tick();
}
function rideTimeline(day) {
  const t = day.timeline;
  const shape = el('div', { class: 'shape', 'aria-hidden': 'true' }, t.map(b => el('div', { style: `flex:${b.to - b.from};background:var(${ZONE[b.zone][0]});height:${ZONE[b.zone][1]}px;opacity:${ZONE[b.zone][2]}` })));
  const btn = el('button', { type: 'button', class: 'btn full', 'data-ridebtn': '' }, ride && ride.date === day.date ? 'Stop ride timer' : 'Start ride timer');
  btn.addEventListener('click', () => (ride ? stopRide() : startRide(day)));
  const open = ride && ride.date === day.date;
  const rows = el('ol', { class: 'rt' }, t.map((b, i) => el('li', { 'data-i': String(i), class: ride && ride.date === day.date && ride.last === i ? 'now' : null, style: `--zc:var(${ZONE[b.zone][0]})` },
    el('span', { class: 'mm' }, `${b.from}–${b.to}`),
    el('div', {}, el('b', {}, b.name), el('span', { class: 'eff' }, `  ${b.effort}`), el('p', {}, b.cue), el('p', { class: 'win' }, `Win: ${b.win}`)))));
  const list = el('details', Object.assign({ class: 'more', 'data-ridelist': '' }, open ? { open: '' } : {}), el('summary', {}, `Minute by minute (${t.length} blocks)`), rows);
  return [shape, el('p', { class: 'src' }, 'Tall blocks are the hard parts. The timer beeps and buzzes at every change and keeps the screen on.'), btn, list];
}

/* ---------- Views ---------- */
function brief(day, week) {
  return el('section', { class: 'brief' },
    el('div', { class: 'tags' }, el('span', { class: 'tag k' }, day.ride ? 'Ride + strength' : KIND[day.kind][0]),
      el('span', { class: 'tag' }, day.ride ? `Ride ${day.ride.minutes} min · lift about 1 h at noon` : `About ${day.minutes} min`),
      day.kind === 'lift' ? el('span', { class: 'tag' }, loc === 'gym' ? 'Gym' : 'Home · floor, chair, your weights') : null),
    el('p', { class: 'disp', style: 'font-size:1.05rem;font-weight:600' }, day.summary),
    day.why ? el('p', {}, day.why) : null,
    day.evidence ? el('details', { class: 'more' }, el('summary', {}, 'The evidence'), evidence(day.evidence)) : null,
    day.safety ? el('div', { class: 'callout' }, day.safety) : null,
    day.baseline ? el('div', { class: 'callout' }, day.baseline) : null,
    readyOf(day.date) && readyOf(day.date) !== 'green' && day.kind !== 'rest' ? el('div', { class: `callout ready ${readyOf(day.date)}` }, el('b', {}, `Today: ${meta.readiness[readyOf(day.date)].label}. `), meta.readiness[readyOf(day.date)].text) : null,
    el('div', { class: 'rule' }, el('b', {}, `This week · ${week.phase.name}. `), week.phase.rule));
}

function rideNodes(n, rd, week, isToday, clock) {
  const box = el('div', { class: 'wx' }, isToday ? 'Wind, gusts and rain for your ride show here.' : 'The weather check works on the day itself.');
  if (isToday) weatherPanel(box, rd, rd.minutes);
  const out = [node(n++, `BEFORE ${clock}`, 'Ride prep', [rd.prep.map((x, i) => el('div', { class: 'row' }, toggle(`prep:${rd.date}:${i}`, x), el('div', {}, x))),
    el('div', { class: 'part' }, 'Ride weather'), box])];
  const rideParts = [el('ol', { class: 'plain' }, rd.how.map(x => el('li', {}, x)))];
  if (rd.timeline) rideParts.push(rideTimeline(rd));
  rideParts.push(el('table', { class: 'eff' }, el('tbody', {}, rd.effort.map(e => el('tr', {}, el('td', {}, e.zone), el('td', {}, e.feel, el('br'), el('span', { class: 'src' }, e.use)))))),
    el('details', { class: 'more' }, el('summary', {}, week.swap.title), media(week.swap.video), el('ol', { class: 'plain' }, week.swap.how.map(x => el('li', {}, x))), el('p', { class: 'src' }, week.swap.note)));
  out.push(node(n++, clock, `${rd.title} · ${rd.minutes} min`, rideParts));
  out.push(coolNode(n++, `AFTER THE RIDE · ${rd.cooldown.minutes} MIN`, rd, rd.cooldown, 'r'));
  return out;
}
const addClock = (hhmm, m) => { const [h, mm] = hhmm.split(':').map(Number); const t = h * 60 + mm + m; return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`; };

function todayView(week, day, isToday) {
  const parts = [callCard(day, isToday), brief(day, week)];
  const tl = el('div', { class: 'tl' });
  let n = 1;
  if (day.kind !== 'rest' && meta.readiness) tl.append(readyNode(n++, day));
  if (day.ride) { const r = rideNodes(n, day.ride, week, isToday, addClock(leaveOf(day), 0)); tl.append(...r); n += r.length; }
  if (day.kind === 'lift') {
    const wu = day.warmup.reduce((a, p) => a + p.minutes, 0);
    const t0 = day.liftTime || '0:00', at = m => day.liftTime ? addClock(t0, m) : hm(m);
    let k = 0;
    tl.append(node(n++, day.liftTime ? `NOON · ${t0}` : t0, `Warm-up · ${wu} min`, [el('p', { class: 'lead' }, day.liftTime ? 'You have been sitting since the ride: get warm, armor the joints, rehearse the moves, then two lighter sets of the first lift.' : 'Get warm, armor the joints, rehearse the moves, then two lighter sets of the first lift.'),
      day.warmup.map((p, pi) => [el('div', { class: 'part' }, p.part, el('small', {}, `  ${p.minutes} min · ${p.goal}`)), p.items.map((x, xi) => moveTile(x, `wu:${day.date}:${pi}:${xi}`, ++k, day.lifts[0].name))])]));
    tl.append(node(n++, at(wu), 'Main lifts · about 40 min', day.lifts.map((ex, i) => liftTile(ex, i, day.date))));
    tl.append(coolNode(n++, at(wu + 40), day));
  } else if (day.kind === 'rest') {
    tl.append(node(n++, 'MORNING · OPTIONAL', 'Mobility and a walk', [el('p', { class: 'lead' }, day.why), day.mobility.map((x, i) => moveRow(x, `mob:${day.date}:${i}`)),
      day.optional ? el('details', { class: 'more' }, el('summary', {}, day.optional.title), el('ol', { class: 'plain' }, day.optional.how.map(x => el('li', {}, x))), el('p', { class: 'src' }, day.optional.note)) : null]));
  } else {
    const r = rideNodes(n, day, week, isToday, addClock(leaveOf(day), 0)); tl.append(...r); n += r.length;
  }
  const mind = mindNode(n, day);
  if (mind) { tl.append(mind); n++; }
  tl.append(stretchNode(n++, day, day.kind === 'rest'));
  tl.append(logNode(n++, day));
  parts.push(tl);
  return parts;
}

function weekView(week, date) {
  const w = weekFor(date, meta.startDate, meta.weeks);
  const monday = addDays(date, -w.dayIndex);
  const today = easternDate();
  const rows = DAY_NAMES.map((nm, i) => {
    const d = week.days[nm], ds = addDays(monday, i);
    const b = el('button', { type: 'button', class: `wd${ds === today ? ' today' : ''}`, style: `--kc:var(${KIND[d.kind][1]})` },
      el('div', { class: 'd' }, el('span', {}, nm.slice(0, 3)), el('b', {}, String(toUTC(ds).getUTCDate()))),
      el('div', { class: 't' }, el('b', {}, d.ride ? `Ride + ${d.title}` : d.title), el('span', {}, d.kind === 'rest' ? 'Optional' : d.ride ? `Ride ${d.ride.minutes} min · lift at noon, about 1 h` : `About ${d.minutes} min · ${KIND[d.kind][0]}`)),
      el('span', { class: 'bar' }));
    b.addEventListener('click', () => { setView('today'); go(ds); });
    return b;
  });
  return [el('div', { class: 'sectionhead' }, el('h2', {}, `Week ${w.real}: ${week.phase.name}`), el('p', {}, week.phase.rule)),
    el('div', { class: 'wk' }, rows),
    el('div', { class: 'sectionhead' }, el('h2', {}, 'Rules')), el('div', { class: 'ci', style: 'margin-top:10px' }, el('ol', { class: 'plain' }, week.rules.map(r => el('li', {}, r))))];
}

const isBuilt = c => !c.built.startsWith('Habit') && !c.built.startsWith('Not yet');
function longView(day) {
  const built = meta.core.filter(isBuilt).length;
  return [el('div', { class: 'sectionhead' }, el('h2', {}, 'The longevity core'),
      el('p', {}, `What Huberman, Peter Attia, the movement coaches and the research agree on. ${built} of ${meta.core.length} are built into your week; the rest are daily habits.`)),
    el('div', { class: 'core' }, meta.core.map(c => el('div', { class: 'ci' },
      el('div', { class: 'top' }, el('h3', {}, c.name), el('span', { class: `badge ${isBuilt(c) ? 'in' : 'hb'}` }, isBuilt(c) ? 'Built in' : 'Habit')),
      el('p', { class: 'dose' }, c.dose), el('p', { class: 'built' }, c.built),
      el('details', { class: 'more' }, el('summary', {}, 'Why'), el('p', { class: 'ev' }, c.why), el('p', { class: 'who' }, `Agreed by: ${c.who}`))))),
    el('div', { class: 'sectionhead' }, el('h2', {}, 'Today, on top of the workout')),
    el('div', { class: 'core' }, day.longevity.map(h => el('div', { class: 'ci' }, el('h3', {}, h.name), el('p', { class: 'dose' }, h.dose), el('p', { class: 'built' }, h.why))),
      day.mental ? el('div', { class: 'ci' }, el('h3', {}, 'Mind'), el('p', { class: 'dose' }, el('a', { href: day.mental.url, target: '_blank', rel: 'noopener' }, day.mental.name), ` · ${day.mental.dose}`)) : null),
    el('div', { class: 'tl', style: 'margin-top:24px' }, stretchNode(1, day, true))];
}

function paintView() {
  const k = `var(${KIND[currentDay.kind][1]})`;
  $('app').style.setProperty('--k', k);
  const isToday = current === easternDate();
  const parts = view === 'week' ? weekView(currentWeek, current) : view === 'long' ? longView(currentDay) : todayView(currentWeek, currentDay, isToday);
  $('main').replaceChildren(...parts.flat(Infinity).filter(Boolean));
  updateProgress();
}

async function render(date) {
  const w = weekFor(date, meta.startDate, meta.weeks);
  const week = await loadWeek(w.file);
  const dayName = DAY_NAMES[w.dayIndex];
  const day = week.days[dayName];
  const today = easternDate();
  current = date; currentWeek = week; currentDay = day;
  $('kicker').textContent = `Week ${w.real} · ${week.phase.name}${w.before ? ' · starts ' + shortDate(meta.startDate) : ''}`;
  $('title').textContent = day.ride ? `Ride + ${day.title.split(' · ')[0]}` : day.title;
  $('sub').textContent = `${date === today ? 'Today · ' : ''}${dayName}, ${shortDate(date)}`;
  const monday = addDays(date, -w.dayIndex);
  $('days').replaceChildren(...DAY_NAMES.map((nm, i) => {
    const d = addDays(monday, i);
    const b = el('button', { type: 'button', 'aria-pressed': String(d === date), class: d === today ? 'today' : '', style: `--kc:var(${KIND[week.days[nm].kind][1]})`, 'aria-label': `${nm} ${shortDate(d)}: ${week.days[nm].title}` },
      nm.slice(0, 3), el('b', {}, String(toUTC(d).getUTCDate())));
    b.addEventListener('click', () => go(d));
    return b;
  }));
  $('date').value = date;
  paintView();
}

function go(date) {
  const url = new URL(location.href);
  if (date === easternDate()) url.searchParams.delete('date'); else url.searchParams.set('date', date);
  history.replaceState(null, '', url);
  render(date).catch(fail);
  window.scrollTo(0, 0);
}
function setView(v) {
  view = v;
  for (const [id, name] of [['tab-today', 'today'], ['tab-week', 'week'], ['tab-long', 'long']]) $(id).setAttribute('aria-pressed', String(v === name));
}
function setLoc(v) {
  loc = v; store.set('loc', v);
  $('loc-home').setAttribute('aria-pressed', String(v === 'home'));
  $('loc-gym').setAttribute('aria-pressed', String(v === 'gym'));
}
function fail() { $('main').replaceChildren(el('section', { class: 'brief' }, el('p', {}, 'The workout could not load. Pull to refresh.'))); }

async function start() {
  const r = await fetch('./program.json');
  if (!r.ok) throw new Error('program unavailable');
  meta = await r.json();
  $('version').textContent = 'Program ' + meta.version;
  setLoc(loc);
  $('loc-home').addEventListener('click', () => { setLoc('home'); paintView(); });
  $('loc-gym').addEventListener('click', () => { setLoc('gym'); paintView(); });
  for (const [id, name] of [['tab-today', 'today'], ['tab-week', 'week'], ['tab-long', 'long']])
    $(id).addEventListener('click', () => { setView(name); paintView(); window.scrollTo(0, 0); });
  $('date').addEventListener('change', e => { if (validDate(e.target.value)) go(e.target.value); });
  $('timer').addEventListener('click', () => { clearInterval(timerId); $('timer').classList.remove('on'); });
  const q = new URLSearchParams(location.search);
  const v = q.get('view');
  if (v === 'week' || v === 'long') setView(v);
  await render(validDate(q.get('date')) ? q.get('date') : easternDate());
}

start().catch(fail);
