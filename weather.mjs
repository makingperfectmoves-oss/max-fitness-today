// Ride weather and the day's call. Pure functions, so they can be tested without a phone.
// Data: Open-Meteo 15-minute forecast plus hourly rain chance, and National Weather Service alerts.
// The location never leaves the phone except to ask these two weather services.

export const COMPASS = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'];
export const dirName = deg => COMPASS[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
export const clockET = ms => new Date(ms).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' });
export function meanDir(degs) {
  const x = degs.reduce((a, d) => a + Math.cos(d * Math.PI / 180), 0), y = degs.reduce((a, d) => a + Math.sin(d * Math.PI / 180), 0);
  return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360;
}

// Thresholds for the call. General guidance, tuned from use.
export const LIMITS = { rainIn: 0.04, popWet: 60, popMaybe: 30, gustSwitch: 35, gustWatch: 25, icyF: 34, coldFeelsF: 20, hotFeelsF: 90 };
const STORM = /thunder|tornado|hurricane|tropical|lightning/i;
const FOG = /fog/i;

// One row per 15 minutes: time, rain, storm code, wind, gusts, direction, temperature, rain chance (from the hour).
export function slots(om) {
  const q = om.minutely_15, h = om.hourly || { time: [], precipitation_probability: [] };
  const pop = t => { let p = 0; h.time.forEach((ht, i) => { if (ht * 1000 <= t && t < ht * 1000 + 36e5) p = h.precipitation_probability[i] ?? 0; }); return p; };
  return q.time.map((t, i) => ({
    t: t * 1000, rain: q.precipitation[i] ?? 0, code: q.weather_code[i] ?? 0, wind: q.wind_speed_10m[i] ?? 0,
    gust: q.wind_gusts_10m[i] ?? 0, dir: q.wind_direction_10m[i] ?? 0, temp: q.temperature_2m[i], feels: q.apparent_temperature[i], pop: pop(t * 1000),
  })).filter(s => s.temp != null);
}

// What the weather does from `start` for `minutes` (the ride plus a little margin).
export function windowStats(sl, start, minutes) {
  const w = sl.filter(s => s.t >= start - 6e4 && s.t < start + minutes * 6e4);
  if (!w.length) return null;
  const max = k => Math.max(...w.map(s => s[k]));
  const min = k => Math.min(...w.map(s => s[k]));
  const wind = Math.round(w.reduce((a, s) => a + s.wind, 0) / w.length);
  const wetSlots = w.filter(s => s.rain > 0.005);
  return {
    fog: w.some(s => s.code === 45 || s.code === 48),
    start, minutes, rainIn: +w.reduce((a, s) => a + s.rain, 0).toFixed(2), pop: max('pop'), thunder: w.some(s => s.code >= 95),
    wind, gust: Math.round(max('gust')), dir: meanDir(w.map(s => s.dir)), temp: Math.round(w[0].temp), feels: Math.round(w[0].feels),
    minTemp: Math.round(min('temp')), minFeels: Math.round(min('feels')), maxFeels: Math.round(max('feels')),
    rainFrom: wetSlots[0]?.t ?? null, rainTo: wetSlots.length ? wetSlots[wetSlots.length - 1].t + 9e5 : null,
  };
}

// Wind along the road: positive = tailwind, negative = headwind, for heading north and heading south.
export function alongRoad(speed, fromDeg) {
  const north = -speed * Math.cos(fromDeg * Math.PI / 180);
  return { north: Math.round(north), south: Math.round(-north), cross: Math.abs(north) < speed * 0.35 };
}
const windWord = v => v === 0 ? 'calm' : v > 0 ? `tailwind ${v} mph` : `headwind ${-v} mph`;

export function verdict(st, alerts = []) {
  if (!st) return 'unknown';
  if (st.thunder || alerts.some(a => STORM.test(a))) return 'storm';
  // Fog (codes 45, 48) or a fog advisory: drivers can't see a bike. Wait for it to lift or switch.
  if (st.fog || alerts.some(a => FOG.test(a))) return 'fog';
  if (st.rainIn >= LIMITS.rainIn || st.pop >= LIMITS.popWet) return 'rain';
  if (st.gust >= LIMITS.gustSwitch) return 'gale';
  if (st.pop >= LIMITS.popMaybe || st.rainIn > 0) return 'maybe';
  return 'dry';
}
const rideable = v => v === 'dry' || v === 'maybe';

// Leave now or later: look at start times every 15 minutes for the next 2 hours.
export function bestStart(sl, from, minutes, alerts = []) {
  const first = Math.ceil(from / 9e5) * 9e5;
  const opts = [];
  for (let s = first; s <= first + 2 * 36e5; s += 9e5) {
    const st = windowStats(sl, s, minutes + 15);
    if (st && st.start + (minutes + 15) * 6e4 <= sl[sl.length - 1].t + 9e5) opts.push({ start: s, st, v: verdict(st, alerts) });
  }
  if (!opts.length) return null;
  const now = opts[0];
  if (rideable(now.v)) {
    // Dry now. Only suggest waiting if the wind drops a lot within the hour and it stays dry.
    const calmer = opts.slice(1, 5).find(o => o.v === 'dry' && o.st.wind <= now.st.wind - 6 && o.st.gust < now.st.gust);
    return { now, pick: now, later: calmer || null };
  }
  const dry = opts.find(o => o.v === 'dry') || opts.find(o => rideable(o.v));
  return { now, pick: dry || null, later: null };
}

function watchList(st) {
  const out = [];
  if (st.gust >= LIMITS.gustWatch && st.gust < LIMITS.gustSwitch) out.push(`gusts to ${st.gust} mph`);
  if (st.minTemp <= LIMITS.icyF) out.push('icy patches');
  if (st.minFeels <= LIMITS.coldFeelsF) out.push(`windchill near ${st.minFeels}°F`);
  if (st.maxFeels >= LIMITS.hotFeelsF) out.push('heat: extra water and electrolytes');
  if (st.pop >= LIMITS.popMaybe && st.pop < LIMITS.popWet) out.push(`a ${st.pop}% chance of rain`);
  return out;
}
const list = a => a.length <= 1 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}`;
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

// The call for the top of the day: one or two short sentences, plus a level (go, watch, switch).
export function dayCall({ kind, leave, sl, alerts = [], sunrise = null, minutes = 45 }) {
  if (kind === 'rest' || kind === 'lift') {
    const st = windowStats(sl, leave, 60);
    if (!st) return null;
    const v = verdict(st, alerts);
    const what = kind === 'rest' ? 'Rest day' : 'Lift day at home';
    if (!rideable(v)) return { level: 'watch', text: `${what}. ${v === 'storm' ? 'Storms' : v === 'fog' ? 'Fog' : v === 'gale' ? 'Strong gusts' : 'Rain'} this morning: skip the walk and do the mobility indoors.` };
    return { level: 'go', text: `${what}. ${st.temp}°F and ${v === 'dry' ? 'dry' : 'mostly dry'} around ${clockET(leave)}: a good morning for a walk in the light.` };
  }
  const b = bestStart(sl, leave, minutes, alerts);
  if (!b) return null;
  const st = b.pick ? b.pick.st : b.now.st;
  const head = st.wind < 4 ? 'almost no wind' : `wind from the ${dirName(st.dir)} at ${st.wind} mph${st.gust >= st.wind + 5 ? `, gusts ${st.gust}` : ''}`;
  const road = alongRoad(st.wind, st.dir);
  const plan = st.wind < 4 || road.cross ? '' : `: ride ${road.north < 0 ? 'north' : 'south'} first so it pushes you home`;
  if (!b.pick) {
    const why = b.now.v === 'storm' ? 'Storms' : b.now.v === 'fog' ? 'Fog' : b.now.v === 'gale' ? `Gusts to ${b.now.st.gust} mph` : 'Rain';
    return { level: 'switch', text: `${why} through the ride window and the next two hours. Switch to the kettlebell circuit today, or another indoor workout.` };
  }
  const watch = watchList(st);
  const temp = `${st.temp}°F${Math.abs(st.feels - st.temp) >= 3 ? ` (feels ${st.feels})` : ''}`;
  if (b.pick !== b.now) {
    const why = b.now.v === 'storm' ? 'storms' : b.now.v === 'fog' ? 'fog' : b.now.v === 'gale' ? 'strong gusts' : 'rain';
    return { level: 'watch', text: `Ride, but leave at ${clockET(b.pick.start)}: the ${why} at ${clockET(b.now.start)} ${why === "rain" || why === "fog" ? "clears" : "clear"} by then. ${cap(temp)}, ${head}${plan}.` +
      (watch.length ? ` Watch for ${list(watch)}.` : '') };
  }
  const wait = b.later ? ` Wind drops to ${b.later.st.wind} mph by ${clockET(b.later.start)} if you can wait.` : '';
  return { level: watch.length ? 'watch' : 'go', text: `Ride at ${clockET(b.pick.start)}. ${cap(temp)}, ${st.rainIn || st.pop >= LIMITS.popMaybe ? 'mostly dry' : 'dry'}, ${head}${plan}.` +
    (watch.length ? ` Watch for ${list(watch)}.` : '') + wait };
}

// The detail lines for the ride panel.
export function rideLines({ sl, leave, minutes, alerts = [], sunrise = null }) {
  const b = bestStart(sl, leave, minutes, alerts);
  if (!b) return null;
  const st = (b.pick || b.now).st;
  const r = alongRoad(st.wind, st.dir);
  const g = st.gust >= st.wind + 5 ? `, gusts ${st.gust}` : '';
  const lines = [];
  lines.push(st.wind < 4 ? 'Wind: almost none, any direction works.'
    : `Riding north: ${windWord(r.north)}${r.north < 0 ? g : ''}. Riding south: ${windWord(r.south)}${r.south < 0 ? g : ''}.` + (r.cross ? ' Mostly a crosswind either way.' : ''));
  lines.push(b.pick === b.now ? (b.later ? `Leave now, or wait until ${clockET(b.later.start)} when the wind drops to ${b.later.st.wind} mph.` : 'Leave now: it does not get better in the next two hours.')
    : b.pick ? `Leave later: ${clockET(b.pick.start)} is the first clear start.` : 'No clear start in the next two hours: kettlebell circuit.');
  lines.push(`Gusts up to ${st.gust} mph.` + (st.gust >= LIMITS.gustSwitch ? ' Too strong to ride safely.' : st.gust >= LIMITS.gustWatch ? ' Hold the bars firmly in open stretches.' : ''));
  lines.push(st.rainIn > 0 && st.rainFrom ? `Rain: ${st.rainIn} in between ${clockET(st.rainFrom)} and ${clockET(st.rainTo)}; chance up to ${st.pop}%.` : `Rain: none expected; chance up to ${st.pop}%.`);
  lines.push(`${st.temp}°F, feels like ${st.feels}°F.` + (st.minTemp <= LIMITS.icyF ? ' Near freezing: watch for ice.' : '') + (st.maxFeels >= LIMITS.hotFeelsF ? ' Hot: extra water and electrolytes.' : ''));
  if (sunrise && sunrise > (b.pick || b.now).start) lines.push(`Sunrise ${clockET(sunrise)}: lights on until then.`);
  if ((b.pick || b.now).st.fog || b.now.v === 'fog') lines.push(b.pick ? 'Fog before then: drivers can\'t see you. Wait for it to lift.' : 'Fog: drivers can\'t see you. Do the kettlebell circuit.');
  if (alerts.length) lines.push(`Weather alert: ${[...new Set(alerts)].join(', ')}.`);
  return { lines, level: b.pick ? (b.pick === b.now ? 'go' : 'watch') : 'switch' };
}
