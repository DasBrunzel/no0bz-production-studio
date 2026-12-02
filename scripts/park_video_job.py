"""Auftrag "Tanz im Park" an das laufende Studio (Port 8766): vier Erwachsene, Ort, Requisite, Tanzvideo + Musik. Aufruf: python park_video_job.py WORKFLOW FRAMES NAME [dry|run [SEED]]
Beispiel: python scripts/park_video_job.py h3.ref2video_hd_a.6 294 tanz_im_park_hd"""
import json
import sys
import urllib.request

B = "http://127.0.0.1:8766"


def post(path, body):
    req = urllib.request.Request(B + path, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode()[:500]}


NOVID = "--ohne-video" in sys.argv
NOAUD = "--ohne-audio" in sys.argv
NOBOX = "--ohne-boombox" in sys.argv
HOCH = "--hochformat" in sys.argv
wf, frames, name = sys.argv[1], int(sys.argv[2]), sys.argv[3]
dry = len(sys.argv) > 4 and sys.argv[4] == "dry"
seed = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5].isdigit() else None  # optional: fester Seed (Wiederholung)
ids = {"Lena": "2/Lena-Berger/Lena-Berger_ganzkoerper.png", "Carmen": "2/Carmen-Delgado/Carmen-Delgado_ganzkoerper.png",
       "Marcus": "2/Marcus-Osei/Marcus-Osei_ganzkoerper.png", "Walter": "2/Walter-Brandt/Walter-Brandt_ganzkoerper.png", "Noah": "2/Noah-Becker/Noah-Becker_ganzkoerper.png"}
order = list(ids) if "--ohne-noah" not in sys.argv else [n for n in ids if n != "Noah"]
refs = [{"id": ids[n], "role": "character", "name": n} for n in order] + [
    {"id": "0/Central-Park-NY/orte_central-park_v02.png", "role": "location", "name": "Central Park"},
    *([] if NOBOX else [{"id": "1/Boombox-Retro/requisiten_boombox_v01.png", "role": "object", "name": "Boombox"}])]
k = len(order)
subj = {"Lena": "Lena, a 22-year-old woman with wavy chestnut hair in a white cropped sweatshirt and light blue jeans",
        "Carmen": "Carmen, a 45-year-old woman with long dark curly hair in a flowing red summer dress",
        "Marcus": "Marcus, a 24-year-old man with a short trimmed beard in a yellow t-shirt and dark grey joggers",
        "Walter": "Walter, a 66-year-old man with white hair, round glasses and a flat cap in a beige linen shirt and olive trousers",
        "Noah": "Noah, a 17-year-old with sandy-blond hair in a green hoodie and blue jeans"}
lines = [f"<Subject {i + 1}> is {subj[n]} (<Picture {i + 1}>)." for i, n in enumerate(order)]
lines += [f"<Subject {k + 1}> is the sunny lawn of Central Park in New York with a paved path, tall elm trees and the Manhattan skyline (<Picture {k + 1}>).",
          *([] if NOBOX else [f"<Subject {k + 2}> is the silver retro boombox standing on the grass (<Picture {k + 2}>)."]),
          *(["<Video 1> is the dance reference: the dance moves and rhythm of the dancer in <Video 1> are transferred to the dancing people."] if NOVID is False else []),
          *([] if NOAUD else ["<Audio 1> is the upbeat dance music of the clip."])]
who = ", ".join(f"<Subject {i + 1}>" for i in range(k))
scene = f"""subject_definitions:
{chr(10).join(lines)}

summary:
[reference generation + motion reference + audio reference] A single continuous wide shot in <Subject {k + 1}> where {who} dance together happily {"" if NOAUD else "to the music of <Audio 1>, "}{"" if NOVID else "using the dance moves of <Video 1>, "}next to <Subject {k + 2}>.

detailed_description:
Wide frontal camera on the sunny lawn, slight slow push-in. {who} dance side by side {"" if NOAUD else "in time with the beat of <Audio 1>, "}smiling and moving freely, each in their own style {"" if NOVID else "based on the dance reference <Video 1>."} Warm afternoon sunlight, shadows of the trees on the grass{"" if NOBOX else f", <Subject {k + 2}> on the ground beside them"}.

overall_soundscape:
{"No sound." if NOAUD else "Only the music of <Audio 1> is audible."}

AVOID: text, logos, extra people, morphing faces, flickering, changing clothes, distorted hands."""
body = {"scene": scene, "refs": refs, "fmt": "16:9", "engine": "h3image", "workflow_id": wf, "project": "video", "name": name, "count": 1, "raw_prompt": True,
        "module": "video", "seed": seed, "vars": {"VID_W": 352 if HOCH else 640, "VID_H": 640 if HOCH else 352, "FRAMES": frames}, "audio": None if NOAUD else "tanzen.mp3", "videos": [] if NOVID else ["tanzen.mp4"], "video_secs": 12}
print(post("/api/preview" if dry else "/api/generate", body))
