#!/usr/bin/env python3
"""Build the public program files from this one source.

Writes:
  program.json            meta: start date, weeks, phases
  weeks/week-NN.json      one small file per week (the page reads these)
  brief/YYYY-MM-DD.txt    one plain line per day, for the 6:00 Day Brief
  brief.json              the same lines in one file

Public repo: only the program goes here. No logs, weights, notes or health details.
"""
import json, os, datetime as dt
from urllib.parse import quote_plus

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = dt.date(2026, 11, 30)  # Monday of the restart week; the first session is Thursday Dec 3 (Lift B)
WEEKS = 8  # open-ended: after week 8 the page repeats week 8 until the evidence review sets block length
PAGE = "https://makingperfectmoves-oss.github.io/max-fitness-today/"
VERSION = "v7.0 (Dec 9 2026): Max's Dec 9 mix: a 45-min ride every weekday morning, full-body lifts at noon Mon/Wed/Fri at home, intervals on Thursday; evidence changes 2, 3, 4, 5, 7, 8 and 2–3 reps left."
# Max, Dec 9: from this date lifts are Mon (A), Wed (B), Fri (A), push-ups on Mon and Fri at noon, Tue is an easy ride, Thu is the interval ride.
MIX_FROM = dt.date(2026, 12, 9)
# Week B (Max, Dec 7): from this date the Tuesday and Thursday lifts move to noon and a 45-min easy ride goes before them.
WEEK_B_FROM = dt.date(2026, 12, 8)
LIFT_TIME = "12:00"


def search(q):
    return "https://www.youtube.com/results?search_query=" + quote_plus(q)


def yt(vid, t, title, by=""):
    """A YouTube video that starts at the right moment (t in seconds)."""
    return {"yt": vid, "t": t, "title": title, "by": by}


def page(url, title, by):
    """A written guide or a short loop on another site."""
    return {"url": url, "title": title, "by": by}


def clip(src, by, note=""):
    """A short silent loop of the move (plays on the page, no sound)."""
    d = {"src": src, "by": by}
    if note: d["note"] = note
    return d


def ath(path, note=""):
    return clip("https://cfvideo.athleanx.com/" + path, "ATHLEAN-X", note)


def fb(num, note=""):
    return clip(f"https://app-media-r2.fitbod.me/v2/{num}/videos/full_720p.mp4", "Fitbod", note)


def pic(file, cap="Start → finish", note=""):
    """Still pictures of the move, from Codex's Workout Hub."""
    d = {"src": "img/" + file, "cap": cap}
    if note: d["note"] = note
    return d


# ---------- Evidence (study names; links where checked) ----------
EV = {
    "acsm": {"text": "ACSM review of resistance training (2026): progressive overload, 2+ days a week, sets near failure build muscle and strength.",
             "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC12965823/"},
    "volume": {"text": "Roughly 10+ hard sets per muscle per week, spread over 2+ days, builds muscle well (Schoenfeld and colleagues' volume research, used by Jeff Nippard)."},
    "grip": {"text": "Low grip strength predicted earlier death across 17 countries (Leong et al., Lancet, 2015)."},
    "balance": {"text": "Not being able to stand 10 seconds on one leg in mid-life was linked to higher death risk (Araújo et al., BJSM, 2022)."},
    "sitrise": {"text": "The sit-to-rise test (getting up off the floor) tracked with survival (Brito et al., Eur J Prev Cardiol, 2012)."},
    "vo2": {"text": "Cardio fitness was one of the strongest predictors of long life in 120,000 treadmill tests (Mandsager et al., JAMA Netw Open, 2018)."},
    "4x4": {"text": "4×4 intervals raised VO2 max more than steady riding at the same total work (Helgerud et al., Med Sci Sports Exerc, 2007)."},
    "zone2": {"text": "Most endurance training in successful programs is easy (about 80%), with a small hard dose (Seiler's polarized-training research)."},
    "sigh": {"text": "5 min a day of cyclic sighing improved mood more than mindfulness meditation in a month-long trial (Balban et al., Cell Rep Med, 2023)."},
    "cold": {"text": "Cold water right after lifting reduced muscle growth over 12 weeks (Roberts et al., J Physiol, 2015)."},
    "cooldown": {"text": "A cool-down does little for soreness, but settles heart rate and is the best slot for mobility (Van Hooren and Peake, Sports Med, 2018).",
                 "url": "https://rd.springer.com/content/pdf/10.1007/s40279-018-0916-2.pdf"},
    "steps": {"text": "Health benefits of daily steps level off around 7,000–8,000 (Paluch et al., Lancet Public Health, 2022)."},
    "protein": {"text": "Protein above about 1.6 g per kg of body weight a day adds little more muscle (Morton et al., BJSM, 2018)."},
}


def ev(*keys):
    return [EV[k] for k in keys]


PHASES = {
    1: ("restart", "Easy restart", "1 set of each lift. Stop every set with 3–4 good reps left. Learn the moves and write down your weights."),
    2: ("stepup", "Step up", "2 sets of each lift, 2–3 good reps left. Only if week 1 felt solid; if not, repeat week 1."),
}
for _w in range(3, WEEKS + 1):
    PHASES[_w] = ("build", "Build", "3 sets, 2–3 good reps left (ACSM 2026: going closer to failure adds nothing). Add reps to the top of the range, then the smallest weight step. If form or recovery slipped, repeat last week instead.")
# Change 3 (Max, Dec 9): a lighter week every 6th week, first Jan 4 to 10. Lighter, not a week off.
PHASES[6] = ("lighter", "Lighter week", "2 sets of each lift, 3–4 good reps left, same weights as last week. Intervals one step shorter. Lighter, not a week off: you come back fresher.")


def sets_for(w):
    """Week 1: 1 set, week 2: 2 sets, then 3 (Max, Dec 2: step up only when the last step felt solid)."""
    return {1: 1, 2: 2, 6: 2}.get(w, 3)

# ---------- Warm-up for lifting days: four parts, about 12 minutes ----------
def move(name, dose, cue, home, gym, source, video=None, why="", clip=None, pic=None):
    d = {"name": name, "dose": dose, "cue": cue, "home": home, "gym": gym, "source": source, "demo": search(name + " " + source.split(" · ")[0])}
    if video: d["video"] = video
    if why: d["why"] = why
    if clip: d["clip"] = clip
    if pic: d["pic"] = pic
    return d


WARMUP = [
    {"part": "Raise temperature", "minutes": 2, "goal": "Get warm and a little out of breath.", "items": [
        move("March or jumping jacks", "1 min", "Easy pace, arms swinging. You should feel warm, not tired.",
             "In place, on the floor.", "Same, or 2 min on a bike or rower.", "ACSM warm-up guidance",
             clip=clip("https://bellinghamathleticclub.com/wp-content/uploads/2020/05/Warmup-Marching-in-place.mp4", "Bellingham Athletic Club"),
             pic=pic("march.jpg")),
        move("Bodyweight squats", "10 slow reps", "Sit between your hips, heels down, stand tall.",
             "Floor.", "Floor.", "Jeff Nippard", pic=pic("bodyweight-squat.jpg", "Start · do · avoid (heels up, knees in)")),
    ]},
    {"part": "Joint armor", "minutes": 5, "goal": "Knees, ankles and shins ready for load.", "items": [
        move("Backward walk", "1–2 min", "Small steps on the balls of your feet. You'll feel the front of your thighs work.",
             "Hallway, driveway or a quiet sidewalk.", "Treadmill walking backward on low speed, or a backward sled drag.",
             "Knees Over Toes", yt("BGoW1IQ4y2E", 0, "Backward walking and tibialis raises"),
             "Strengthens the knee in its safest direction and warms it up fast."),
        move("Tibialis raise", "1 × 20", "Back against a wall, heels a foot forward, lift your toes toward your shins, lower slowly.",
             "Against any wall.", "Same, or a tib bar.", "Knees Over Toes", yt("BGoW1IQ4y2E", 0, "Backward walking and tibialis raises"),
             "The shin muscle is the knee's and ankle's shock absorber."),
        move("Knee-over-toe split squat", "1 × 6 per side", "Long split stance, front knee travels past the toes, back knee drops toward the floor. Hold the chair or a wall for balance.",
             "Bodyweight, one hand on the chair back.", "Bodyweight, hold a rack for balance.",
             "Knees Over Toes", yt("ZUFAAjqiMvQ", 0, "ATG split squat and tibialis raise"),
             "Trains the knee where it's usually weakest: fully bent."),
        move("Patrick step (floor version)", "1 × 10 per side", "Stand on one foot, slowly bend that knee forward over the toes until the other heel touches the floor in front.",
             "Floor; hold the chair for balance.", "Aerobic step or a low plate stack.",
             "Knees Over Toes", yt("16AjEFQADvI", 0, "Patrick step"),
             "Builds the muscle just above the knee that protects it on stairs and step-downs."),
    ]},
    {"part": "Rehearse the patterns", "minutes": 3, "goal": "Hips, back and shoulders through the ranges you'll lift in.", "items": [
        move("Lunge and reach", "4 per side", "Step into a long lunge, reach the same-side arm up and rotate toward the front leg.",
             "Floor.", "Floor.", "ATHLEAN-X", yt("AGj7wEn1jLo", 22, "Dynamic lunge and reach", "ATHLEAN-X")),
        move("Squat to stand", "5 slow reps", "Hold your toes, drop the hips into a squat, chest up, then straighten the legs.",
             "Floor.", "Floor.", "CaliMove", yt("x81rwumG3bE", 108, "Squat-to-toe-touch mobility", "CaliMove")),
        move("Shoulder prep", "8 arm circles, 6 swings", "Big slow circles forward and back, then cross-body arm swings.",
             "Floor.", "Floor.", "Jeff Nippard", yt("E81GN-3A8XM", 442, "Dynamic shoulder preparation", "Jeff Nippard"),
             clip=fb(729, "Shows the forward circles; add the swings.")),
        move("Dead hang", "20–30 sec", "Hang from the pull-up bar, shoulders relaxed, breathe slowly. No bar: hold two heavy kettlebells at your sides for 30 sec.",
             "Your pull-up bar (no bar: heavy kettlebell hold).", "Pull-up bar.", "ATHLEAN-X · Knees Over Toes",
             why="Opens the shoulders and builds grip, a marker of long life."),
    ]},
    {"part": "Ramp-up sets", "minutes": 2, "goal": "Groove the first lift before the real sets.", "items": [
        move("First lift, light", "8 reps at about half your working weight", "Same form as the real sets, nice and smooth.",
             "Your first lift today.", "Your first lift today.", "Jeff Nippard · ATHLEAN-X"),
        move("First lift, medium", "4 reps at about three-quarters", "Then rest 1 minute and start set 1.",
             "Your first lift today.", "Your first lift today.", "Jeff Nippard · ATHLEAN-X"),
    ]},
]

# Thursday adds Codex's leg swings (no gear) to the pattern rehearsal.
LEG_SWINGS = move("Leg swings", "10 front-to-back + 10 side-to-side per leg", "Hold the chair or a wall, stand tall, swing through an easy range. Don't force the end of it.",
                  "Hold the chair or a wall.", "Hold a rack or a wall.", "E3 Rehab · CaliMove", why="Warms the hips through the range the deadlift and split squat use. From Codex's program.")
WARMUP_B = [dict(p, items=p["items"] + [LEG_SWINGS]) if p["part"] == "Rehearse the patterns" else p for p in WARMUP]

# ---------- Cool-downs (research thread, Nov 16; merged with Codex's, Dec 2) ----------
COOL_LIFT = {
    "minutes": 10, "goal": "Settle the heart rate, use the warm muscles for mobility, and practice the moves that predict a long life.",
    "items": [
        move("Easy walk outside", "2 min", "Step outside if you can: this doubles as your morning light.",
             "Outside, or around the house.", "Outside or a slow treadmill.", "Huberman"),
        move("Couch stretch", "30 sec per side", "Back knee on a cushion against the couch or wall, squeeze that glute, stay tall.",
             "Against the couch or a wall.", "Against a bench.", "JR Stretch", yt("dWOgSebEAAM", 172, "Couch hip-flexor stretch", "JR Stretch")),
        move("90/90 hip switches", "6 per side", "Sit with both knees bent at 90°, rotate both knees side to side, stay tall.",
             "Floor.", "Floor or a mat.", "JR Stretch", yt("fdBakoYR0GU", 203, "90/90 hip switches", "JR Stretch")),
        move("Open book", "5 per side", "Lie on your side, knees bent, open the top arm across to the other side, follow it with your eyes.",
             "Floor.", "Floor or a mat.", "JR Stretch", yt("fdBakoYR0GU", 146, "Side-lying open book", "JR Stretch"), clip=fb(3353)),
        move("Dead hang", "30 sec", "Relaxed hang, breathe. No bar: lat stretch on all fours (sink hips back, arms long).",
             "Your pull-up bar (no bar: all-fours lat stretch).", "Pull-up bar.", "Movement by David",
             yt("eQHmKJh20_c", 403, "All-fours lat stretch (no-bar option)", "Movement by David")),
        move("Towel hamstring stretch", "Up to 60 sec per side", "Lie on your back, a towel around one foot, and gently straighten that knee until you feel the back of the leg. Don't force it.",
             "Floor and a towel.", "Floor and a strap or towel.", "NHS · E3 Rehab", why="From Codex's program: a gentle hamstring stretch while the muscles are warm."),
        move("Wall shoulder stretch", "Up to 60 sec", "Hands on the wall at shoulder height, walk back and let your hips sink back so your arms go overhead. Rock gently in a comfortable range.",
             "A wall.", "A wall or a rack.", "E3 Rehab", why="From Codex's program: keeps the overhead range the presses and pull-ups need."),
        move("Single-leg stand", "30 sec per side", "Stand on one foot, tall. When it's easy, close your eyes.",
             "Floor.", "Floor.", "Peter Attia · Knees Over Toes", why=EV["balance"]["text"]),
        move("Floor get-ups", "3 reps", "Sit down on the floor and stand back up using as little help from your hands as you can.",
             "Floor.", "Floor or a mat.", "Movement by David · CaliMove", why=EV["sitrise"]["text"]),
        move("Physiological sighs", "1 min", "Two inhales through the nose (the second one short, to top up), then one long slow exhale through the mouth. Repeat.",
             "Sitting or lying down.", "Sitting or lying down.", "Huberman", why=EV["sigh"]["text"]),
    ],
}

COOL_RIDE = {
    "minutes": 10, "goal": "Let the heart rate come down slowly, then loosen what the bike tightens.",
    "items": [
        move("Easy spin home", "5 min", "Lowest effort, light gear, breathing back to normal.",
             "On the bike.", "On the bike.", "USA Cycling"),
        move("Knee-to-wall ankle stretch", "45 sec per side", "Foot a hand's width from the wall, push the knee toward the wall, heel down.",
             "Against any wall.", "Against any wall.", "Knees Over Toes"),
        move("Hamstring rocks", "8 per side", "Soft knees, hinge at the hips and rock gently into the back of the leg.",
             "Floor.", "Floor.", "JR Stretch", yt("dWOgSebEAAM", 99, "Hinged hamstring rocks", "JR Stretch")),
        move("Half-kneeling hip flexor", "30 sec per side", "Back knee down on a cushion, tuck the hips under, lean forward a little.",
             "Floor, cushion under the knee.", "Floor or a mat.", "Movement by David",
             yt("eQHmKJh20_c", 26, "Half-kneeling hip-flexor lunge", "Movement by David"),
             clip=fb(485), pic=pic("hip-flexor.jpg", "The position")),
        move("Calf stretch", "30 sec per side", "Hands on the wall, back leg straight, heel down.",
             "Against any wall.", "Against any wall.", "JR Stretch", pic=pic("calf-stretch.jpg", "Back leg straight, heel down")),
        move("Open book", "5 per side", "Lie on your side, knees bent, open the top arm across to the other side, follow it with your eyes.",
             "Floor.", "Floor or a mat.", "JR Stretch", yt("fdBakoYR0GU", 146, "Side-lying open book", "JR Stretch"), clip=fb(3353)),
        move("All-fours lat stretch", "30 sec", "On hands and knees, sink your hips back toward your heels with your arms long. No shoulder pinching.",
             "Floor.", "Floor or a mat.", "Movement by David", yt("eQHmKJh20_c", 403, "All-fours lat stretch", "Movement by David")),
        move("Physiological sighs", "1 min", "Two nose inhales, one long exhale.",
             "Anywhere.", "Anywhere.", "Huberman", why=EV["sigh"]["text"]),
    ],
}

# ---------- Main lifts ----------
def yt_search(q, title, by):
    """A YouTube search, used only where no checked video is linked yet."""
    return {"url": search(q), "title": title, "by": by}

def lift(name, sets, reps, rest, why, setup, steps, avoid, progress, home, gym, source, video, evidence,
         gym_video=None, no_gear=None, limits=None, clip=None, pic=None, gym_clip=None):
    d = {"name": name, "sets": sets, "reps": reps, "rest": rest, "why": why, "setup": setup, "steps": steps,
         "avoid": avoid, "progress": progress, "home": home, "gym": gym, "source": source,
         "cue": steps[0], "video": video, "evidence": evidence, "demo": search(name + " " + source.split(" · ")[0])}
    if gym_video: d["gymVideo"] = gym_video
    if no_gear: d["noGear"] = no_gear
    if limits: d["limits"] = limits
    if clip: d["clip"] = clip
    if pic: d["pic"] = pic
    if gym_clip: d["gymClip"] = gym_clip
    return d


DOUBLE = "When every set reaches the top of the rep range with good form, add the smallest weight step next time."


def lift_a(s):
    return [
        lift("Goblet squat", s, "8–10", 120,
             "The squat builds the whole lower body: thighs, glutes and the knees that carry you for life.",
             "Hold one heavy dumbbell or kettlebell upright against your chest, feet shoulder-width, toes slightly out.",
             ["Breathe in and brace as if about to be poked in the stomach.", "Sit down between your hips, knees following the toes, whole foot on the floor.",
              "Go as low as you can keep your chest up, then stand up smoothly."],
             "Heels lifting, knees caving in, rounding the lower back at the bottom.",
             DOUBLE + " Past about 45 kg the dumbbell gets awkward to hold: switch to a front-loaded barbell squat.",
             "Goblet squat with one dumbbell or kettlebell.", "Barbell back squat in a rack with safeties, or hack squat, 6–8 reps.",
             "ATHLEAN-X · Jeff Nippard",
             page("https://learn.athleanx.com/articles/legs-for-men/how-to-do-goblet-squats", "How to do goblet squats", "ATHLEAN-X"),
             ev("acsm", "volume"), gym_video=yt("kIXcoivzGf8", 276, "Hack squat", "Jeff Nippard"),
             clip=ath("2024/06/Goblet-squat.mp4"), pic=pic("goblet-squat.jpg", "Start · do · avoid (knees caving)"), gym_clip=fb(157)),
        lift("Floor press", s, "8–10", 120,
             "Your pressing strength for chest, shoulders and triceps. The floor stops the elbows at a shoulder-friendly depth, so no bench is needed.",
             "Lie on the floor, knees bent, a dumbbell in each hand over your chest.",
             ["Pull your shoulder blades back and down into the floor.", "Lower slowly until your upper arms touch the floor, elbows about 45° from your body.",
              "Pause a moment, then press up without bouncing."],
             "Flaring the elbows straight out, bouncing the arms off the floor.",
             DOUBLE,
             "Dumbbell floor press, lying on the floor.", "Flat dumbbell bench press.",
             "ATHLEAN-X · Jeff Nippard",
             page("https://learn.athleanx.com/articles/how-to-do-the-floor-press", "How to do the floor press", "ATHLEAN-X"),
             ev("acsm"), gym_video=yt("fGm-ef-4PVk", 215, "Flat dumbbell bench press", "Jeff Nippard"),
             clip=ath("2020/02/dumbbell-floor-press.mp4"), pic=pic("floor-press.jpg", "Start → finish", "Picture shows a barbell; dumbbells move the same way."), gym_clip=fb(100)),
        lift("Pull-up", s, "5–10", 120,
             "The best upper-back and arm builder there is, and it trains the grip that tracks with a long life.",
             "Hands on the bar a little wider than your shoulders, palms facing away.",
             ["Start from a full hang, shoulders pulled down away from the ears.", "Pull your chest toward the bar, elbows driving toward your back pockets.",
              "Lower slowly, about 3 seconds, all the way to a full hang."],
             "Kicking or swinging, half reps, dropping fast.",
             "Fewer than 5? Jump to the top and lower slowly for 5 seconds, 5 reps (no band needed). When you hit 3 × 10, hold a dumbbell between your feet.",
             "Your pull-up bar.", "Pull-ups, or neutral-grip lat pulldown for 8–10.",
             "Jeff Nippard · CaliMove", yt("Hdc7Mw6BIEE", 0, "The best way to do pull-ups for a wide back"),
             ev("acsm", "grip"), gym_video=yt("jLvqKgW-_G8", 239, "Neutral-grip lat pulldown", "Jeff Nippard"), gym_clip=fb(429),
             no_gear="No bar: one-arm dumbbell row, other hand on the chair seat, 10 per side."),
        lift("Romanian deadlift", s, "8–10", 120,
             "Builds the hamstrings and glutes and teaches the hip hinge that protects your back when you lift anything.",
             "Stand tall holding the barbell (or two dumbbells) in front of your thighs, feet hip-width.",
             ["Soften the knees and push your hips straight back.", "Let the weight slide down your thighs, back flat, until the hamstrings stretch (usually just below the knee).",
              "Squeeze the glutes and stand up tall."],
             "Rounding the back, bending the knees into a squat, letting the weight drift away from the legs.",
             DOUBLE,
             "Barbell or two dumbbells.", "Barbell Romanian deadlift.",
             "ATHLEAN-X · Jeff Nippard", yt("uYG3CneV-Pw", 179, "Dumbbell Romanian deadlift", "ATHLEAN-X"),
             ev("acsm"), clip=ath("2024/03/Romanian-deadlift-with-dumbbells.mp4")),
        lift("Bulgarian split squat", min(2, s), "8–10 per side", 90,
             "One leg at a time: strength, balance and knee health in one move, with no bench needed.",
             "Stand about two feet in front of the chair, top of your back foot on the seat.",
             ["Drop the back knee straight down.", "Let the front knee travel forward over the toes as you go lower.",
              "Push through the whole front foot to stand up. Do all reps on one side, then switch."],
             "Front heel lifting, wobbling side to side, a chair that slides (put it against a wall).",
             "Bodyweight until 10 clean reps, then hold dumbbells. " + DOUBLE,
             "Back foot on the chair seat, dumbbells when bodyweight gets easy.", "Back foot on a bench, dumbbells.",
             "Knees Over Toes · Jeff Nippard", yt("_yWl3DxRCJY", 0, "Bulgarian split squat guide"),
             ev("acsm", "balance")),
        lift("Lateral raise", s, "12–15", 60,
             "Side shoulders give the upper body its width, and the big presses barely train them. Light weight, strict form.",
             "Stand tall, a light dumbbell in each hand at your sides, elbows slightly bent.",
             ["Raise the arms out to the sides, leading with the elbows, up to shoulder height.",
              "Pause a moment, then lower slowly, about 2–3 seconds.", "Keep the shoulders down, away from the ears."],
             "Swinging the body, shrugging, going heavy and using momentum.",
             "Add reps before weight; the smallest dumbbell step is a big jump here. " + DOUBLE,
             "Two light dumbbells.", "Cable or dumbbell lateral raise.",
             "Jeff Nippard · ATHLEAN-X", page("https://fitbod.me/exercises/dumbbell-lateral-raise", "Dumbbell lateral raise", "Fitbod"),
             ev("volume"), pic=pic("lateral-raise.jpg")),
        lift("Ab wheel rollout", s, "6–10", 60,
             "Trains the core to stop the lower back from arching: the core's real job when you lift and carry.",
             "Kneel on a folded towel, hands on the wheel under your shoulders.",
             ["Tuck the ribs down and squeeze the glutes.", "Roll out slowly only as far as your lower back stays flat.",
              "Pull back with your abs, not your hips."],
             "Lower back sagging, hips shooting back first on the return.",
             "Roll a little farther each week. 3 × 10 to full stretch from the knees is excellent.",
             "Your ab wheel.", "Ab wheel, or cable crunch for 10–12.",
             "ATHLEAN-X", yt("5I3LgiumTJM", 0, "Ab wheel rollout progression"),
             ev("acsm")),
        lift("Farmer carry", min(2, s), "40 m (about 45 sec)", 60,
             "Grip, core, shoulders and posture all at once. Grip strength is one of the best-studied markers of a long life.",
             "A heavy kettlebell in each hand, handles in the middle of your palms.",
             ["Stand tall, shoulders down and back.", "Walk with short, quick steps, eyes forward.", "Set them down with a flat back."],
             "Leaning, shrugging, letting the weights swing.",
             "Add weight when 40 m feels easy. A strong long-term target: your body weight split between both hands.",
             "Two kettlebells (or dumbbells).", "Heavy dumbbells or a trap bar.",
             "ATHLEAN-X · Peter Attia", yt("R6gZoAzAhCg", 378, "Farmer carry", "ATHLEAN-X"),
             ev("grip"), clip=ath("2019/07/farmers-carry.mp4")),
    ]


def push_up(s):
    # Change 4 (Max, Dec 9): more chest work, push-ups on two lift days (Mon and Fri, the Lift A days).
    return lift("Push-up", s, "8–15", 90,
                "More chest work: the two-day plan gave the chest only about 3 hard sets a week. Push-ups add chest, shoulders and triceps with no gear.",
                "Hands a little wider than your shoulders on the floor, body straight from head to heels.",
                ["Brace and squeeze your glutes so your hips don't sag.", "Lower until your chest is a fist above the floor, elbows about 45° from your body.",
                 "Press the floor away until your arms are straight."],
                "Hips sagging or piking up, elbows flared straight out, half reps.",
                "Fewer than 8? Hands on the chair seat (against a wall) until 15 are easy, then the floor. Past 15 on the floor: slow the lowering to 3 seconds, then feet on the chair.",
                "On the floor (hands on the chair seat to make it easier).", "Dumbbell bench press or machine chest press, 8–12.",
                "ATHLEAN-X · Jeff Nippard", yt_search("push up perfect form ATHLEAN-X", "Push-up form (YouTube search)", "ATHLEAN-X"),
                ev("acsm", "volume"))


def nordic(s):
    # Change 5 (Max, Dec 9): Nordic hamstring curls instead of the one-leg glute bridge, starting at 2 sets of 3–5.
    return lift("Nordic hamstring curl", 2, "3–5", 120,
                "The back of the thigh, trained while it lengthens: the hamstring exercise with the strongest research for keeping hamstrings strong.",
                "Kneel on a folded towel, ankles hooked under a heavy couch or held down, body straight from knees to head.",
                ["Brace, squeeze your glutes, hips straight.", "Lower forward as slowly as you can, about 3–5 seconds.",
                 "Catch yourself with your hands, push back up with your hands, and repeat."],
                "Bending at the hips, dropping fast at the start, a couch that slides.",
                "Stay at 2 sets of 3–5 until every rep is slow all the way down. Then add a rep a week up to 2 × 8, then lower from farther.",
                "Ankles under a heavy couch, knees on a towel.", "Nordic curl bench, or lying leg curl for 8–12.",
                "Knees Over Toes · Jeff Nippard", yt_search("nordic hamstring curl at home beginner", "Nordic hamstring curl (YouTube search)", "Knees Over Toes"),
                ev("acsm"))


def lift_b(s):
    return [
        lift("Deadlift", s, "5–6", 150,
             "The biggest whole-body strength lift: back, hips, legs and grip. Done well, it makes everyday lifting safe.",
             "Bar over the middle of your feet, feet hip-width, hands just outside the legs.",
             ["Shins to the bar, hips down until the back is flat, chest up.", "Take the slack out of the bar, then push the floor away.",
              "Stand tall, then lower with control, hips back first."],
             "Rounding the back, jerking the bar, letting it drift forward.",
             "Start with two dumbbells. Move to the barbell from the floor once every rep looks the same. " + DOUBLE,
             "Two dumbbells first, then the barbell from the floor once your form is solid.", "Barbell or trap bar deadlift.",
             "Jeff Nippard · ATHLEAN-X", yt("VL5Ab0T07e4", 0, "Build a bigger deadlift with perfect technique"),
             ev("acsm", "grip")),
        lift("Overhead press", s, "8–10", 120,
             "Builds the shoulders and keeps them strong overhead, a range many people lose with age.",
             "Stand tall, feet hip-width, a dumbbell in each hand at shoulder height.",
             ["Brace, squeeze your glutes, ribs down.", "Press straight up until the arms are long, head slightly forward at the top.", "Lower slowly to the shoulders."],
             "Leaning back, arching the lower back, pressing forward instead of up.",
             DOUBLE + " Standing also trains your core and balance.",
             "Standing dumbbell press.", "Standing dumbbell or barbell overhead press.",
             "ATHLEAN-X · Jeff Nippard", yt("cxn0l7ejTbc", 140, "Dumbbell overhead press", "ATHLEAN-X"),
             ev("acsm"), clip=ath("2019/12/chVYfo3XRd5tWPzQGI.mp4")),
        lift("Row", s, "8–10", 90,
             "Balances all the pressing and sitting: upper back, rear shoulders and posture.",
             "Bent over with a flat back holding the barbell, or one hand on the chair seat with a dumbbell in the other.",
             ["Let the arm(s) hang long.", "Pull the elbows toward your hips, squeeze the shoulder blades together.", "Pause, then lower slowly."],
             "Jerking the torso up, shrugging toward the ears.",
             DOUBLE,
             "Bent-over barbell row, or one-arm dumbbell row with a hand on the chair.", "Chest-supported row or cable row.",
             "Jeff Nippard · ATHLEAN-X", yt("jLvqKgW-_G8", 533, "Rows (chest-supported shown)", "Jeff Nippard"),
             ev("acsm", "volume"), clip=ath("2020/02/dumbbell-tripod-row.mp4", "Demo braces on a bench; your free hand goes on the chair seat."),
             pic=pic("row.jpg", "Start → finish, hand on the chair"), gym_clip=fb(546)),
        lift("Knee strength (reverse Nordic)", min(2, s), "6–10", 90,
             "Strengthens the front of the knee and thigh through a long range, a Knees Over Toes staple for durable knees.",
             "Kneel on a folded towel, knees hip-width, body straight from knees to head.",
             ["Lean back slowly, hips straight, only as far as you can control.", "Come back up the same way.",
              "The back of the leg gets its own lift next: Nordic hamstring curls."],
             "Bending at the hips, dropping past the range you control.",
             "Lean a little farther back each week. Add a small weight at your chest when 10 reps are easy.",
             "Reverse Nordic on the floor.", "Leg extension for 10–15, light, through the full range.",
             "Knees Over Toes", yt("zl1m3DoiAec", 0, "Reverse Nordic"),
             ev("acsm"), limits="Coach-led drill. Long-range knee work is well supported; research on this exact drill is limited."),
        lift("Calf raise", min(2, s), "12–15 per side", 60,
             "Strong calves and Achilles carry the ankles and knees through every step, stair and pedal stroke. A Knees Over Toes staple.",
             "Stand on one foot on a stair edge or the flat floor, fingertips on the wall or the chair back for balance.",
             ["Rise as high as you can onto the ball of the foot.", "Pause 1 second at the top.",
              "Lower slowly, about 3 seconds, heel all the way down (below the step if you use one)."],
             "Bouncing, rolling onto the outside of the foot, rushing the way down.",
             "When 15 slow reps per side are easy, hold a dumbbell in the same-side hand.",
             "One leg at a time, on a stair or the floor.", "Standing or seated calf-raise machine, or the same on a step.",
             "Knees Over Toes · NHS", page("https://www.nhs.uk/live-well/exercise/strength-exercises/", "Calf raises, step by step", "NHS"),
             ev("acsm")),
        lift("Curl and triceps", s, "12–15 each", 75,
             "Direct arm work adds size the big lifts miss, for little time.",
             "Stand with a dumbbell in each hand.",
             ["Curl both dumbbells up, elbows still, lower slowly.", "Then one overhead triceps extension: one dumbbell held in both hands behind your head, press up.",
              "That's one round. Rest, repeat."],
             "Swinging the body, elbows drifting forward on curls.",
             DOUBLE,
             "Dumbbell curls, then an overhead dumbbell extension.", "Cable or dumbbell curls, then cable overhead extension.",
             "ATHLEAN-X · Jeff Nippard",
             page("https://learn.athleanx.com/articles/how-to-do-bicep-curls", "How to do bicep curls", "ATHLEAN-X"),
             ev("volume"), clip=ath("2019/04/dumbbell_biceps_curl.mp4", "Shows the curl; the triceps press follows.")),
        lift("Hanging knee raise", s, "8–12", 60,
             "Lower abs and grip together, plus a free shoulder stretch from the hang.",
             "Hang from the bar, shoulders active.",
             ["Curl your knees up toward your chest, rounding the lower back a little.", "Lower slowly, no swinging."],
             "Swinging, using momentum.",
             "When 3 × 12 is easy, straighten the legs a little more each week.",
             "Your pull-up bar.", "Captain's chair or pull-up bar.",
             "ATHLEAN-X · CaliMove", yt("Pr1ieGZ5atk", 0, "Hanging leg raise"),
             ev("grip"), no_gear="No bar: lying leg raises on the floor, lower back pressed down, 10–15 reps."),
        lift("Side plank", min(2, s), "30 sec per side", 45,
             "One of the McGill Big 3 for a strong, healthy lower back.",
             "Lie on your side, elbow under the shoulder, knees bent to start.",
             ["Lift the hips so your body is a straight line.", "Breathe normally and hold."],
             "Hips sagging or rolling back.",
             "Knees bent, then straight legs, then 45 seconds.",
             "On the floor.", "On the floor.",
             "McGill Big 3", page("https://fitbod.me/exercises/side-plank-with-knees-bent", "Side plank with knees bent", "Fitbod"),
             ev("acsm")),
        lift("Suitcase carry", min(2, s), "30 m per side", 60,
             "One heavy weight in one hand trains the side core to keep you upright: carrying groceries, luggage, kids.",
             "One heavy kettlebell in one hand.",
             ["Stand perfectly upright, don't lean away.", "Walk with short steps. Switch hands."],
             "Leaning toward or away from the weight.",
             "Add weight when 30 m feels easy. If the session runs long, this is the first thing to cut.",
             "One kettlebell.", "One heavy dumbbell.",
             "ATHLEAN-X", yt("ixkQaZXVQjs", 452, "Suitcase carry", "ATHLEAN-X"),
             ev("grip"), clip=ath("2021/01/suitcase-carry.mp4")),
    ]


# ---------- Rides ----------
PREP = ["Front and rear lights on (dark until about 6:40).", "Water bottle; add electrolytes if it's hot and humid.",
        "Squeeze the tires and test the brakes.", "Helmet, phone, ID."]

EFFORT = [
    {"zone": "Easy (Zone 2)", "feel": "3–4 out of 10. You can talk in full sentences; you could breathe through your nose.", "use": "The weekday morning rides, warm-ups, cool-downs."},
    {"zone": "Moderate", "feel": "5–6 out of 10. Sentences get short.", "use": "Only the end of the 4×4 warm-up."},
    {"zone": "Hard", "feel": "7–8 out of 10 for now: short phrases, strong but controlled, never a sprint.", "use": "The hard rounds of the interval ride only."},
]


def easy_minutes(w):
    return 45  # Max, Dec 2: "45 minutes at talking pace. That is what I ride now."


def blk(a, b, name, effort, cue, win, zone):
    """One block of the ride, minute a to minute b (from Codex's v3 ride timeline)."""
    return {"from": a, "to": b, "name": name, "effort": effort, "cue": cue, "win": win, "zone": zone}


def easy_ride(w, day):
    m = easy_minutes(w)
    return {
        "kind": "ride", "title": "Easy ride", "minutes": m,
        "summary": f"{m} min at talking pace (Zone 2).",
        "how": [
            "First 5 min very easy.",
            f"Then {m - 10} min steady: you could hold a conversation in full sentences. If you can't, slow down.",
            "Last 5 min very easy, then the 10-min cool-down below.",
        ],
        "why": "Easy riding builds the heart's base and burns fat without eating into your lifting. Most of your cardio should feel this easy.",
        "evidence": ev("zone2", "vo2"),
        "source": "Zone 2 research (Peter Attia, Huberman)",
        "safety": "6:00 is still dark until about 6:40: front and rear lights on.",
        "prep": PREP, "effort": EFFORT, "cooldown": COOL_RIDE,
        "timeline": [
            blk(0, 5, "Easy warm-up", "2–3 out of 10", "Spin an easy gear and let your cadence rise.", "Warm, no strain.", "easy"),
            blk(5, m - 5, "Steady Zone 2", "3–4 out of 10 · full sentences", "Smooth pace you could hold all morning. If talking gets hard, ease off.", "The last minute feels like the first.", "steady"),
            blk(m - 5, m, "Easy finish", "2 out of 10", "Light gear, let your breathing settle.", "Talking easily before you stop.", "easy"),
        ],
        "swap": True,
    }


def four_by_four(w):
    # Max, Dec 2: Codex's gentler version until the evidence review sets the build-up.
    rounds, hard, easy, effort = 4, 1, 2, "7–8 out of 10"
    minutes = 10 + rounds * hard + (rounds - 1) * easy + 5
    return {
        "kind": "intervals", "title": f"4×4 build-up ({rounds}×{hard} min)", "minutes": minutes,
        "summary": f"{rounds} rounds of {hard} min hard at {effort}, {easy} min easy between.",
        "how": [
            "10 min warm-up, building from easy to moderate.",
            f"{rounds} rounds: {hard} min hard at {effort} (short phrases, strong but controlled, never a sprint), with {easy} min easy spinning between.",
            "5 min easy to finish, then the cool-down below.",
            "Dead legs from Thursday? Do a 45-min easy ride instead. That beats a bad interval day.",
            "The rounds get longer only after the evidence review, and only when this felt solid.",
        ],
        "intervals": {"warm": 10, "rounds": rounds, "hard": hard, "easy": easy},
        "why": "Once a week, this is the best-studied way to raise heart fitness (VO2 max), one of the strongest markers of long life. Starting short lets you earn the full 4×4.",
        "evidence": ev("4x4", "vo2"),
        "source": "Norwegian 4×4 (Helgerud et al.) · Codex's ramp-up",
        "safety": "Pick a quiet stretch of road with no stop lights for the hard rounds. Lights on in the dark.",
        "prep": PREP, "effort": EFFORT, "cooldown": COOL_RIDE,
        "timeline": interval_timeline(rounds, hard, easy, effort),
        "swap": True,
    }


def interval_timeline(rounds, hard, easy, effort, total=None):
    t = [blk(0, 5, "Easy warm-up", "2–3 out of 10", "Spin an easy gear.", "Warm, no strain.", "easy"),
         blk(5, 10, "Build to moderate", "5–6 out of 10", "Raise the effort a little each minute.", "Ready for the first hard round.", "steady")]
    m = 10
    for r in range(1, rounds + 1):
        t.append(blk(m, m + hard, f"Hard round {r} of {rounds}", f"{effort} · short phrases",
                     "Strong and steady, not a sprint. Sit down, smooth pedals.", "Same power at the end of the round as the start.", "hard"))
        m += hard
        if r < rounds:
            t.append(blk(m, m + easy, "Easy spin", "2–3 out of 10", "Light gear, breathe it down.", "Breathing settles before the next round.", "easy"))
            m += easy
    if total and total - 5 > m:
        t.append(blk(m, total - 5, "Easy ride", "3–4 out of 10 · full sentences", "Back to talking pace for the rest of the ride.", "Breathing fully settled.", "steady"))
        m = total - 5
    t.append(blk(m, m + 5, "Easy finish", "2 out of 10", "Light gear, let your breathing settle.", "Talking easily before you stop.", "easy"))
    return t


# Change 2 (Max, Dec 9): the hard rounds grow 1 min a week (4×2, 4×3, then 4×4), each step only after a
# "could do a fifth round" day. Week 2 is still 4×1. The lighter week (6) goes one step shorter.
HARD_MIN = {1: 1, 2: 1, 3: 2, 4: 3, 5: 4, 6: 3, 7: 4, 8: 4}


def intervals_v7(w):
    rounds, hard, effort = 4, HARD_MIN[w], "7–8 out of 10"
    easy = 3 if hard >= 3 else 2
    total = 45
    work = 10 + rounds * hard + (rounds - 1) * easy
    full = hard == 4
    return {
        "kind": "intervals", "title": f"Interval ride ({rounds}×{hard} min)", "minutes": total,
        "summary": f"45-min ride with {rounds} rounds of {hard} min hard at {effort}, {easy} min easy between.",
        "how": [
            "10 min warm-up, building from easy to moderate.",
            f"{rounds} rounds: {hard} min hard at {effort} (short phrases, strong but controlled, never a sprint), with {easy} min easy spinning between.",
            f"Then easy riding to 45 min ({total - work} min), and the cool-down below.",
            "Step up 1 min next week only if today's last round felt like you could do a fifth. If not, repeat this length.",
            "Dead legs from Wednesday's lift? Ride 45 min easy instead. That beats a bad interval day.",
        ] + (["Optional, your call on the day: once the full 4×4 feels comfortable, a max heart rate test can replace one interval day."] if full else []),
        "intervals": {"warm": 10, "rounds": rounds, "hard": hard, "easy": easy},
        "why": "Once a week, this is the best-studied way to raise heart fitness (VO2 max), one of the strongest markers of long life. Adding a minute a week lets you earn the full 4×4.",
        "evidence": ev("4x4", "vo2"),
        "source": "Norwegian 4×4 (Helgerud et al.) · build-up from the Dec 8 evidence review",
        "safety": "Pick a quiet stretch of road with no stop lights for the hard rounds. Lights on in the dark.",
        "prep": PREP, "effort": EFFORT, "cooldown": COOL_RIDE,
        "timeline": interval_timeline(rounds, hard, easy, effort, total),
        "swap": True,
    }


SWAP = {
    "title": "Bad-weather swap: kettlebell circuit",
    "how": [
        "5 rounds, 1 min rest between rounds (about 25 min):",
        "15 kettlebell swings",
        "8 goblet squats",
        "8 push-ups",
        "30 sec plank",
        "40 m kettlebell carry",
        "Optional: 20–30 min walk after.",
    ],
    "note": "Keep it moderate, about 6–7 out of 10, so you're fresh for the lifting days.",
    "video": yt("bVuSK5RQUhQ", 0, "Kettlebell swing fundamentals"),
    "source": "ATHLEAN-X · CaliMove",
}

MOBILITY = [
    move("Cat-cow", "10 slow reps", "On all fours, round the back up, then let it sink, moving one segment at a time.",
         "Floor.", "Floor or a mat.", "Fitbod", page("https://fitbod.me/exercises/cat-cow", "Cat-cow", "Fitbod"), pic=pic("cat-cow.jpg", "Sink, then round")),
    move("90/90 hip switches", "10", "Both knees at 90°, rotate side to side, stay tall.",
         "Floor.", "Floor.", "JR Stretch", yt("fdBakoYR0GU", 203, "90/90 hip switches", "JR Stretch")),
    move("Deep squat rocks", "1 min", "Sink into a deep squat, holding the chair if needed, rock gently side to side.",
         "Floor, chair for support.", "Floor.", "JR Stretch", yt("dWOgSebEAAM", 225, "Deep-squat rocks", "JR Stretch")),
    move("Open book", "6 per side", "Side-lying, open the top arm across, follow it with your eyes.",
         "Floor.", "Floor.", "JR Stretch", yt("fdBakoYR0GU", 146, "Side-lying open book", "JR Stretch"), clip=fb(3353)),
    move("Figure-four hip stretch", "30 sec per side", "On your back, ankle over the other knee, pull gently.",
         "Floor.", "Floor.", "Movement by David", yt("eQHmKJh20_c", 285, "Supine figure-four", "Movement by David"), clip=fb(489)),
    move("Dead hang", "30–60 sec total", "Relaxed hang (no bar: heavy kettlebell hold).",
         "Pull-up bar.", "Pull-up bar.", "ATHLEAN-X", why=EV["grip"]["text"]),
    move("McGill Big 3", "3 rounds of short holds", "Curl-up, bird dog, side plank: 8–10 sec holds, a few reps each.",
         "Floor.", "Floor.", "Stuart McGill"),
    move("Single-leg stand and floor get-ups", "1 min + 3 reps", "Balance on each foot, then sit down and stand up with as little hand help as you can.",
         "Floor.", "Floor.", "Peter Attia", why=EV["balance"]["text"]),
    move("Hip and shoulder circles", "3 slow circles per side", "Keep the rest of the body still and draw the biggest slow circle you can control with one hip, then one shoulder.",
         "Floor, hold the chair for balance.", "Floor.", "Prehab (Nick Buonforte, DPT)", why="From Codex's program: slow, controlled joint circles keep the full range."),
    move("Walk in the morning light", "20–30 min", "Outside, easy pace.", "Outside.", "Outside.", "Huberman"),
]

REST = {
    "kind": "rest", "title": "Rest or mobility", "minutes": 15,
    "summary": "Optional 15 min mobility and a walk in the morning light. Rest is fine too.",
    "mobility": MOBILITY,
    "why": "Moving every joint through its full range keeps it that way. Balance and getting up off the floor are two of the simplest predictors of a long, independent life.",
    "evidence": ev("balance", "sitrise"),
    "source": "JR Stretch · CaliMove · Movement by David · McGill · Huberman",
    "swap": False,
}

LIFT_C = {
    "title": "Optional Lift C (Saturday, 30 min)",
    "how": ["3 rounds: 8–12 push-ups, 5–8 chin-ups (no bar: one-arm rows), 10 goblet squats, 15 kettlebell swings. Rest 90 sec between rounds."],
    "note": "Only if you feel fresh. A third lifting day builds muscle faster.",
    "source": "Jeff Nippard (training frequency)",
}

MENTAL = [
    {"name": "Calm · Be Present", "url": "https://www.youtube.com/watch?v=ZToicYcHIOU"},
    {"name": "Priory · Body Scan", "url": "https://www.youtube.com/watch?v=aH72AScs0qk"},
    {"name": "Dr Julie · Mindfulness", "url": "https://www.youtube.com/watch?v=svVDEkBQxpU"},
]

RULES_V7 = [
    "Step up only when the last step felt solid. If form or recovery slipped, repeat last week.",
    "Missed a ride: let it go.",
    "Missed a lift: just do the next one. Never two lift days in a row, never cram the weekend.",
    "Two or more missed sessions, sick, travelling, or a week without lifting: come back with 1 set per lift, 3–4 good reps left, and no hard intervals.",
    "Never double up, never punish yourself with extra cardio.",
    "Dead legs on Thursday: ride 45 min easy instead of the intervals.",
    "Rain or lightning at ride time: do the kettlebell circuit instead.",
    "Every 6th week is lighter (first: Jan 4 to 10). Lighter, not a week off.",
    "Every 3 months (first in early March): time a one-leg stand per side, count how many hands and knees you need to get up off the floor, and time a dead hang. Tell Genesis the numbers; they stay private, never on this page.",
]

RULES = [
    "Step up only when the last step felt solid. If form or recovery slipped, repeat last week.",
    "Missed a ride: let it go. Don't move it onto a lifting day.",
    "Missed Tuesday's lift: move it only if a rest day still sits before Thursday's. Otherwise just do Thursday.",
    "Two or more missed sessions, sick, travelling, or a week without lifting: come back with 1 set per lift, 3–4 good reps left, and no hard intervals.",
    "Never double up, never cram the weekend, never punish yourself with extra cardio.",
    "Dead legs on Friday: do a 45-min easy ride instead of the intervals.",
    "Rain or lightning at ride time: do the kettlebell circuit instead.",
]

# ---------- Longevity habits, picked per day ----------
L = {
    "light": {"name": "Morning light", "dose": "5–10 min outside within an hour of waking", "why": "Sets the body clock for better sleep and morning alertness.", "source": "Huberman"},
    "light_ride": {"name": "Morning light", "dose": "Done by riding outside", "why": "Sets the body clock for better sleep and morning alertness.", "source": "Huberman"},
    "cold": {"name": "No cold shower today", "dose": "Wait about 6 hours after lifting", "why": EV["cold"]["text"] + " Muscle is goal one, so keep cold to ride days, if you like it.", "source": "Huberman · Roberts 2015"},
    "protein": {"name": "Protein", "dose": "About 1.6 g per kg of body weight a day; a good serving with breakfast", "why": EV["protein"]["text"], "source": "Jeff Nippard · Morton 2018"},
    "steps": {"name": "Steps and a walk after meals", "dose": "About 7,000–8,000 steps; 10 min easy walk after the biggest meal", "why": EV["steps"]["text"] + " A short walk after eating also blunts the blood-sugar spike, which matters on a desk day.", "source": "Peter Attia · Paluch 2022"},
    "hang": {"name": "Dead-hang target", "dose": "Build toward 2 minutes total; test once a month", "why": EV["grip"]["text"] + " Peter Attia uses a 2-minute hang as a benchmark.", "source": "Peter Attia"},
    "sleep": {"name": "Sleep basics", "dose": "Same wake time every day, dark and cool room, last caffeine 8–10 hours before bed", "why": "Sleep is when muscle repairs; Huberman and Attia rank it with exercise.", "source": "Huberman · Peter Attia"},
    "sigh": {"name": "Calm breathing", "dose": "1–5 min of physiological sighs, any stressful market moment", "why": EV["sigh"]["text"], "source": "Huberman"},
    "balance": {"name": "Balance and floor get-ups", "dose": "1 min single-leg stands + 3 hands-free get-ups", "why": EV["balance"]["text"], "source": "Peter Attia"},
    "water": {"name": "Water", "dose": "A glass before you train", "why": "You wake up a little dry; it makes the first minutes easier.", "source": "ACSM"},
}
LONGEVITY = {
    "lift": ["light", "cold", "protein", "hang", "sleep"],
    "ride": ["light_ride", "balance", "steps", "sleep", "sigh"],
    "intervals": ["light_ride", "balance", "steps", "sleep", "sigh"],
    "rest": ["light", "steps", "protein", "sleep"],
}


# ---------- The longevity core: what the experts agree on ----------
# Each point is shared by most of Max's sources and backed by research. "built" says how this program covers it.
CORE = [
    {"name": "Morning sunlight", "dose": "5–10 min outside within an hour of waking; 15–20 if cloudy",
     "who": "Huberman · Peter Attia · Matthew Walker", "built": "Ride days: done by riding outside. Lift days: the cool-down walk is outside.",
     "why": "Light in the eyes early sets the body clock, which drives sleep quality, morning alertness and evening melatonin."},
    {"name": "Sleep 7–9 hours, same wake time", "dose": "Dark, cool room; last caffeine 8–10 h before bed; no alcohol close to bed",
     "who": "Huberman · Peter Attia · Matthew Walker · ACSM", "built": "Your 6:00 wake-up is already fixed. Your watch tracks the rest.",
     "why": "Sleep is when muscle repairs and memory consolidates; short sleep raises the risk of nearly every chronic disease."},
    {"name": "Easy cardio (Zone 2), 150+ min a week", "dose": "Talking pace, most of your cardio",
     "who": "Peter Attia · Huberman · WHO and ACSM guidelines", "built": "A 45-min ride every weekday morning (Week B), plus walks.",
     "why": EV["zone2"]["text"]},
    {"name": "One hard cardio session a week", "dose": "Intervals like the Norwegian 4×4",
     "who": "Peter Attia · Huberman · Helgerud et al.", "built": "Thursday interval ride, building to the full 4×4.",
     "why": EV["vo2"]["text"]},
    {"name": "Strength training 2+ days a week", "dose": "All major muscles, near failure, getting heavier over time",
     "who": "Peter Attia · Jeff Nippard · ATHLEAN-X · ACSM", "built": "Full body at noon: Lift A Monday, Lift B Wednesday, Lift A Friday.",
     "why": "Muscle and strength protect blood sugar, bones and independence; strength falls fastest after 50 unless trained."},
    {"name": "Enough protein", "dose": "About 1.6 g per kg of body weight a day, spread over meals",
     "who": "Peter Attia · Huberman · Jeff Nippard", "built": "Protein with breakfast after training.",
     "why": EV["protein"]["text"]},
    {"name": "Move all day", "dose": "7,000–8,000 steps; a 10-min walk after the biggest meal",
     "who": "Peter Attia · Huberman · Paluch 2022", "built": "Not yet tracked. Steps from your watch come in a later stage.",
     "why": EV["steps"]["text"]},
    {"name": "Balance and stability", "dose": "1–2 min a day on one leg; get up off the floor without hands",
     "who": "Peter Attia · Knees Over Toes · Movement by David", "built": "In every lift-day cool-down and the daily stretch.",
     "why": EV["balance"]["text"] + " " + EV["sitrise"]["text"]},
    {"name": "Grip and carries", "dose": "Dead hang toward 2 min total; heavy carries",
     "who": "Peter Attia · ATHLEAN-X", "built": "Farmer and suitcase carries; hangs in the warm-up and cool-down.",
     "why": EV["grip"]["text"]},
    {"name": "Daily mobility", "dose": "10 min: hips, hamstrings, ankles, upper back, shoulders",
     "who": "Knees Over Toes · JR Stretch · Movement by David · CaliMove", "built": "The daily longevity stretch below.",
     "why": "Range of motion is use-it-or-lose-it. All four movement coaches agree on the same short list: hips, ankles, hamstrings, upper back and shoulders."},
    {"name": "Calm the stress response", "dose": "1–5 min of physiological sighs, or a short meditation",
     "who": "Huberman · Peter Attia", "built": "Every cool-down ends with sighs; a meditation link each day.",
     "why": EV["sigh"]["text"]},
    {"name": "Little or no alcohol, no smoking", "dose": "The less the better",
     "who": "Peter Attia · Huberman · WHO", "built": "Habit, not in the workout.",
     "why": "Both are among the clearest, best-documented drags on healthy lifespan and on sleep."},
    {"name": "Yearly check-up and blood work", "dose": "Once a year",
     "who": "Peter Attia", "built": "Habit; results stay private.",
     "why": "Blood pressure, cholesterol (including ApoB), blood sugar (A1c) and vitamin D catch problems early and guide supplements."},
]

# ---------- Readiness check (from Codex's Workout Hub): 30 seconds before you start ----------
READINESS = {
    "green": {"label": "Good to go", "text": "Slept all right, feel normal: do the card as written."},
    "yellow": {"label": "So-so", "text": "Poor sleep, unusual soreness or low energy: stop every set with 3 good reps left and drop one set from each lift. Ride days: easy pace only; swap the 4×4 for an easy ride."},
    "red": {"label": "Not today", "text": "Sick, dizzy, chest pressure, faintness or unusual breathlessness: no workout today. Rest, and get checked if it doesn't pass."},
}

# ---------- Daily longevity stretch (10 min, any time) ----------
STRETCH = [
    move("Couch stretch", "45 sec per side", "Back knee on a cushion against the couch, squeeze that glute, stay tall. Opens the hip flexors that sitting shortens.",
         "Against the couch or a wall.", "Against a bench.", "Knees Over Toes · JR Stretch", yt("dWOgSebEAAM", 172, "Couch hip-flexor stretch", "JR Stretch")),
    move("Hamstring rocks", "8 per side", "Soft knees, hinge at the hips, rock gently into the back of the leg.",
         "Floor.", "Floor.", "JR Stretch", yt("dWOgSebEAAM", 99, "Hinged hamstring rocks", "JR Stretch")),
    move("90/90 hip switches", "8 per side", "Both knees at 90°, rotate side to side, stay tall.",
         "Floor.", "Floor.", "JR Stretch", yt("fdBakoYR0GU", 203, "90/90 hip switches", "JR Stretch")),
    move("Knee-to-wall ankle stretch", "45 sec per side", "Foot a hand's width from the wall, drive the knee toward the wall, heel down.",
         "Against any wall.", "Against any wall.", "Knees Over Toes"),
    move("Deep squat hold", "1 min", "Sink into the bottom of a squat, heels down if you can; hold the chair for support.",
         "Floor, chair for support.", "Floor.", "JR Stretch · CaliMove", yt("dWOgSebEAAM", 225, "Deep-squat rocks", "JR Stretch")),
    move("Open book", "6 per side", "Side-lying, open the top arm across, follow it with your eyes.",
         "Floor.", "Floor.", "JR Stretch", yt("fdBakoYR0GU", 146, "Side-lying open book", "JR Stretch"), clip=fb(3353)),
    move("Chest opener", "45 sec", "Hold a broomstick or belt behind your shoulders and open the chest in an easy range.",
         "Broomstick or belt.", "Bar or band.", "Movement by David", yt("QaKuVOhikaY", 334, "Chest stretch with broomstick or belt", "Movement by David")),
    move("Dead hang or lat sink", "30–60 sec", "Relaxed hang from the bar. No bar: on all fours, sink your hips back with arms long.",
         "Pull-up bar, or the floor.", "Pull-up bar.", "Movement by David", yt("eQHmKJh20_c", 403, "All-fours lat stretch", "Movement by David")),
    move("Single-leg stand", "30 sec per side", "Tall on one foot; close your eyes when it's easy.",
         "Floor.", "Floor.", "Peter Attia", why=EV["balance"]["text"]),
]

LIFT_A_TITLE = "Lift A · full body"
LIFT_B_TITLE = "Lift B · full body"


def mix_day(w, name, date, s, lift_min):
    """Max's Dec 9 mix: ride every weekday morning; Mon Lift A, Wed Lift B, Fri Lift A, at noon (push-ups on the two Lift A days); Thu intervals."""
    if name in ("Saturday", "Sunday"):
        d = dict(REST)
    elif name == "Tuesday":
        d = easy_ride(w, name)
    elif name == "Thursday":
        d = intervals_v7(w)
    else:
        if name == "Wednesday":
            lifts = lift_b(s)
            k = next(i for i, x in enumerate(lifts) if x["name"].startswith("Knee strength"))
            lifts.insert(k + 1, nordic(s))
            d = {"kind": "lift", "title": LIFT_B_TITLE, "minutes": 65,
                 "summary": "Deadlift · overhead press · row · knee strength · Nordic curl · calf raise · arms · knee raise · side plank · carry",
                 "why": "The middle lift of three: different lifts for the same muscles, plus knee, hamstring and core work for the long run.",
                 "warmup": WARMUP_B, "lifts": lifts}
        else:
            lifts = lift_a(s)
            f = next(i for i, x in enumerate(lifts) if x["name"] == "Floor press")
            lifts.insert(f + 1, push_up(s))
            d = {"kind": "lift", "title": LIFT_A_TITLE, "minutes": 65,
                 "summary": "Squat · press · push-up · pull-up · Romanian deadlift · split squat · lateral raise · ab wheel · carry",
                 "why": "Full body three times a week: about 10 hard sets per muscle a week, which the research ties to muscle and strength, in about an hour each.",
                 "warmup": WARMUP, "lifts": lifts}
        d.update({"evidence": ev("acsm", "volume"), "cooldown": COOL_LIFT, "swap": False})
        d = dict(d, date=date.isoformat(), weekday=name)
        d["ride"] = dict(easy_ride(w, name), date=date.isoformat(), weekday=name)
        d["liftTime"] = LIFT_TIME
        d["summary"] = f"Morning: {d['ride']['minutes']}-min easy ride. Noon: " + d["summary"]
    d = dict(d, date=date.isoformat(), weekday=name)
    d["longevity"] = [L[k] for k in LONGEVITY[d["kind"]]]
    return d


def build_week(w):
    phase_id, phase_name, rule = PHASES[w]
    s = sets_for(w)
    lift_min = {1: 40, 2: 50}.get(w, 65)
    days = {}
    for i, name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]):
        date = START + dt.timedelta(days=(w - 1) * 7 + i)
        if date >= MIX_FROM:
            days[name] = mix_day(w, name, date, s, lift_min)
            continue
        if name in ("Monday", "Wednesday"):
            d = easy_ride(w, name)
        elif name == "Tuesday":
            d = {"kind": "lift", "title": "Lift A · full body", "minutes": lift_min,
                 "summary": "Squat · press · pull-up · Romanian deadlift · split squat · lateral raise · ab wheel · carry",
                 "why": "Full body twice a week: every muscle gets trained twice, which the research favors for muscle and strength.",
                 "evidence": ev("acsm", "volume"),
                 "warmup": WARMUP, "lifts": lift_a(s), "cooldown": COOL_LIFT, "swap": False}
        elif name == "Thursday":
            d = {"kind": "lift", "title": "Lift B · full body", "minutes": lift_min + 5,
                 "summary": "Deadlift · overhead press · row · knee strength · calf raise · arms · knee raise · side plank · carry",
                 "why": "The second full-body day: different lifts for the same muscles, plus knee and core work for the long run.",
                 "evidence": ev("acsm", "volume"),
                 "warmup": WARMUP_B, "lifts": lift_b(s), "cooldown": COOL_LIFT, "swap": False}
        elif name == "Friday":
            d = four_by_four(w)
        else:
            d = dict(REST)
            if name == "Saturday" and w >= 3:
                d = dict(REST, optional=LIFT_C)
        d = dict(d, date=date.isoformat(), weekday=name)
        if d["kind"] == "lift" and date >= WEEK_B_FROM:
            # Week B: the morning ride first, the lift at noon (about an hour).
            d["ride"] = dict(easy_ride(w, name), date=date.isoformat(), weekday=name)
            d["liftTime"] = LIFT_TIME
            d["summary"] = f"Morning: {d['ride']['minutes']}-min easy ride. Noon: " + d["summary"]
        d["longevity"] = [L[k] for k in LONGEVITY[d["kind"]]]
        days[name] = d
    for i, d in enumerate(days.values()):
        if "longevity" not in d: d["longevity"] = [L[k] for k in LONGEVITY[d["kind"]]]
        m = MENTAL[((w - 1) * 7 + i) % len(MENTAL)]
        d["mental"] = dict(m, dose="3–5 min, after the workout or any time today")
    if w == 1:
        for nm in ("Tuesday", "Thursday"):
            days[nm]["baseline"] = "Easy restart: 1 set of each lift, 3–4 good reps left. Write down the weight you use for each lift and reply with your numbers, so next time starts from them."
    cardio = sum(d["minutes"] for d in days.values() if d["kind"] in ("ride", "intervals")) + sum(d["ride"]["minutes"] for d in days.values() if d.get("ride"))
    new = START + dt.timedelta(days=(w - 1) * 7 + 6) >= MIX_FROM
    rules = (RULES_V7 if new else RULES) + [f"This week's riding: about {cardio} min. Guidelines ask for at least 150 min of moderate activity a week; walks add to it."]
    return {"week": w, "phase": {"id": phase_id, "name": phase_name, "rule": rule},
            "days": days, "swap": SWAP, "daily": [L["water"]["dose"] + ".", "Protein with breakfast after training."], "rules": rules}


def brief_line(w, d):
    url = f"{PAGE}?date={d['date']}"
    if d["kind"] == "lift":
        extra = {1: "easy restart: 1 set of each lift, 3–4 reps left; ", 2: "2 sets of each lift; ", 6: "lighter week: 2 sets, 3–4 reps left; "}.get(w, "")
        main = f"{d['title']}, {d['minutes']} min ({extra}home; gym version on the card)"
        if d.get("ride"):
            main = f"Easy ride {d['ride']['minutes']} min in the morning (bad weather: kettlebell circuit), then {d['title']} around noon, about an hour ({extra}home)"
    elif d["kind"] == "rest":
        main = "Rest day. Optional 15 min mobility and a walk in the morning light"
    elif d["kind"] == "ride":
        main = f"{d['title']}, {d['summary'][:-1]}. Bad weather: kettlebell circuit"
    else:
        main = f"{d['title']}: {d['summary']} About {d['minutes']} min. Bad weather: kettlebell circuit"
    return f"Workout (week {w}, {d['weekday']}): {main}. Card: {url} Reply: done, skip, or your numbers."


def main():
    os.makedirs(os.path.join(ROOT, "weeks"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "brief"), exist_ok=True)
    lines = {}
    for w in range(1, WEEKS + 1):
        week = build_week(w)
        with open(os.path.join(ROOT, "weeks", f"week-{w:02d}.json"), "w") as f:
            json.dump(week, f, ensure_ascii=False, separators=(",", ":"))
        for d in week["days"].values():
            line = brief_line(w, d)
            lines[d["date"]] = line
            with open(os.path.join(ROOT, "brief", d["date"] + ".txt"), "w") as f:
                f.write(line + "\n")
    # Brief lines keep going past the last week by repeating it, up to a year.
    for w in range(WEEKS + 1, 53):
        week = build_week(WEEKS)
        for i, d in enumerate(week["days"].values()):
            date = START + dt.timedelta(days=(w - 1) * 7 + i)
            d = dict(d, date=date.isoformat())
            line = brief_line(w, d)
            lines[d["date"]] = line
            with open(os.path.join(ROOT, "brief", d["date"] + ".txt"), "w") as f:
                f.write(line + "\n")
    with open(os.path.join(ROOT, "brief.json"), "w") as f:
        json.dump(lines, f, ensure_ascii=False, indent=1)
    meta = {"version": VERSION, "timeZone": "America/New_York", "startDate": START.isoformat(), "weeks": WEEKS,
            "core": CORE, "stretch": STRETCH, "readiness": READINESS,
            "phases": {str(k): v[1] for k, v in PHASES.items()},
            "afterLastWeek": f"Repeats week {WEEKS} until the evidence review sets the block length."}
    with open(os.path.join(ROOT, "program.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
