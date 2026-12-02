"""Video-Test mit anderer Kleidung (Studio, Port 8766): V1 = Outfit-Bilder direkt als Referenz (Person + Outfit je Person), V2 = Person im neuen Look (zuvor per Outfit-Swap erzeugt).
Aufruf: python scripts/outfit_video_job.py [SEED ...]  (Basis, 192 Bilder = 8 s, 640x352, ohne Audio/Video-Referenz)"""
import json
import sys
import urllib.request

B = "http://127.0.0.1:8766"
LENA, MARCUS = "2/Lena-Berger/Lena-Berger_ganzkoerper.png", "2/Marcus-Osei/Marcus-Osei_ganzkoerper.png"
KLEID, ANZUG = "1/Outfit-Sommerkleid/outfits_Outfit-Sommerkleid_v01.png", "1/Outfit-Anzug/outfits_Outfit-Anzug_v01.png"
LENA_LOOK = "2/Lena-Berger/outfit-tests_outfit_Lena_Outfit-Sommerkleid_qwen21_lora_v01.png"
MARCUS_LOOK = "2/Marcus-Osei/outfit-tests_outfit_Marcus_Outfit-Anzug_qwen21_lora_v01.png"
PARK = "0/Central-Park-NY/orte_central-park_v02.png"


def post(path, body):
    req = urllib.request.Request(B + path, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode()[:300]}


def job(name, refs, scene, seed):
    body = {"scene": scene, "refs": [{"id": i, "role": "character", "name": n} for n, i in refs], "fmt": "16:9", "engine": "h3image", "workflow_id": f"h3.ref2video_base_a.{len(refs)}",
            "project": "outfit-tests", "name": name, "count": 1, "raw_prompt": True, "module": "video", "seed": seed, "vars": {"VID_W": 640, "VID_H": 352, "FRAMES": 192}}
    print(name, post("/api/generate", body))


dance = ("They dance happily next to each other in {park}, smiling and moving freely, wide frontal camera, slow push-in, warm afternoon sunlight. "
         "AVOID: text, logos, extra people, morphing faces, changing clothes, flickering.")
for seed in [int(x) for x in sys.argv[1:]] or [11]:
    v1 = ("subject_definitions:\n<Subject 1> is Lena, a 22-year-old woman with wavy chestnut hair (<Picture 1>), wearing the floral summer dress with sandals shown in <Picture 2>.\n"
          "<Subject 2> is Marcus, a 24-year-old man with a short trimmed beard (<Picture 3>), wearing the navy business suit with burgundy tie and black shoes shown in <Picture 4>.\n"
          "<Subject 3> is the sunny lawn of Central Park (<Picture 5>).\n\nsummary:\n[reference generation] <Subject 1> and <Subject 2> dance together in <Subject 3>. "
          "Both keep exactly the clothes from their outfit pictures, not the clothes of their person pictures.\n\ndetailed_description:\n" + dance.format(park="<Subject 3>"))
    job(f"outfit_video_direkt_s{seed}", [("Lena", LENA), ("Kleid", KLEID), ("Marcus", MARCUS), ("Anzug", ANZUG), ("Park", PARK)], v1, seed)
    v2 = ("subject_definitions:\n<Subject 1> is Lena, a 22-year-old woman with wavy chestnut hair in a floral summer dress and sandals (<Picture 1>).\n"
          "<Subject 2> is Marcus, a 24-year-old man with a short trimmed beard in a navy business suit with burgundy tie (<Picture 2>).\n"
          "<Subject 3> is the sunny lawn of Central Park (<Picture 3>).\n\nsummary:\n[reference generation] <Subject 1> and <Subject 2> dance together in <Subject 3>.\n\ndetailed_description:\n" + dance.format(park="<Subject 3>"))
    job(f"outfit_video_look_s{seed}", [("Lena", LENA_LOOK), ("Marcus", MARCUS_LOOK), ("Park", PARK)], v2, seed)
