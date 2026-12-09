import { slots, dayCall, rideLines, alongRoad } from '../weather.mjs';
import assert from 'node:assert';
const base = Date.parse('2026-12-08T11:00:00Z')/1000; // 6:00 ET
function om({rain=()=>0, code=()=>0, wind=()=>10, gust=()=>16, dir=()=>315, temp=()=>40, pop=()=>10}) {
  const n=40, t=[...Array(n)].map((_,i)=>base+i*900);
  return { minutely_15:{ time:t, precipitation:t.map((_,i)=>rain(i)), weather_code:t.map((_,i)=>code(i)), wind_speed_10m:t.map((_,i)=>wind(i)), wind_gusts_10m:t.map((_,i)=>gust(i)), wind_direction_10m:t.map((_,i)=>dir(i)), temperature_2m:t.map((_,i)=>temp(i)), apparent_temperature:t.map((_,i)=>temp(i)-6)},
    hourly:{ time:[...Array(11)].map((_,i)=>base+i*3600), precipitation_probability:[...Array(11)].map((_,i)=>pop(i)) } };
}
const leave = (base+15*60)*1000, sunrise=(base+50*60)*1000;
const say = (name, o) => { const sl=slots(om(o)); const c=dayCall({kind:'ride',leave,sl,sunrise}); const r=rideLines({sl,leave,minutes:45,sunrise}); console.log(`\n## ${name}\n[${c.level}] ${c.text}\n - ${r.lines.join('\n - ')}`); return c; };
assert.deepEqual(alongRoad(10,0), {north:-10,south:10,cross:false});
assert.equal(alongRoad(10,90).cross, true);
let c=say('dry, NW wind', {}); assert.equal(c.level,'go');
c=say('rain until 7:30', {rain:i=>i<6?0.03:0, pop:i=>i<1?80:10}); assert.match(c.text,/leave at 7:30/i);
c=say('storm all morning', {code:()=>95}); assert.equal(c.level,'switch');
c=say('gusty 30', {gust:()=>30, wind:()=>18}); assert.match(c.text,/gusts to 30/);
c=say('calm later', {wind:i=>i<4?20:8, gust:i=>i<4?28:12}); 
c=say('cold', {temp:()=>30});
const sl=slots(om({})); console.log('\nrest:', dayCall({kind:'rest',leave,sl}).text);

c=say('fog code 45 early', {code:i=>i<5?45:3}); assert.match(c.text,/leave at 7:15/i); assert.match(c.text,/fog/i);
{ const sl=slots(om({})); const c2=dayCall({kind:'ride',leave,sl,alerts:['Dense Fog Advisory'],sunrise}); assert.equal(c2.level,'switch'); assert.match(c2.text,/Fog/); console.log('\n## dense fog advisory\n'+c2.text); }
