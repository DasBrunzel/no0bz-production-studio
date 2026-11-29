#!/usr/bin/env python3
"""Erzeugt aus der Referenzbild-Planung (REFERENZBILD-PROMPTS.md) eine Puppen-Version.

Struktur, IDs und Reihenfolge bleiben; Sets werden zu Miniatur-Kulissen, Requisiten zu
puppengrossen Props, Figuren zu Marionetten (Charakterboegen als Referenz).
Aufruf: make_puppet_plan.py ORIGINAL.md AUSGABEORDNER
Schreibt REFERENZBILD-PROMPTS_PUPPEN.md und plan_puppen.json (maschinenlesbar, fuer Runner).
"""
import json, re, sys
from pathlib import Path

# Zuordnung Bandmitglied -> Puppe (Vorschlag nach Instrument/Rolle, hier aenderbar)
FIG = {
    "4.1": ("Jessy", "Rasta-Marionette Saengerin", "Rasta-Marionette_ Charakterbogen der Sängerin.png",
            "the singer puppet with long dreadlocks and a red-yellow-green headband"),
    "4.2": ("Kade", "Holzpuppen-Bassist", "Holzpuppen-Bassist_ Charakterbogen mit Posen.png",
            "the stocky bassist puppet with a red headband and a goatee"),
    "4.3": ("Rei", "Holzpuppen-Gitarrist", "Holzpuppen-Gitarrist_ Charakterbogen und Posen.png",
            "the thin guitarist puppet with glasses and curly hair"),
    "4.4": ("Aleksi", "Moxxaro (Marionette)", "Moxxaro Marionetten-Charakterbogen.png",
            "the punk puppet Moxxaro with grey swept-back hair and a grey goatee, hanging from marionette strings"),
    "4.5": ("Marcus", "Marionetten-Schlagzeugerin", "Marionetten-Schlagzeugerin_ Charakterdesign und Posen.png",
            "the drummer puppet with a huge blond-brown mane"),
}
SET_STYLE = ("Handcrafted miniature set built for wooden marionette puppets: every wall, prop and surface is a detailed "
             "practical miniature made of wood, plaster, cardboard and tiny real objects, shot with a macro lens with a slight "
             "tilt-shift look, warm practical lights, glossy 3D stop-motion toy aesthetic, empty of any characters.")
PROP_STYLE = ("Product-style reference photo of a handmade puppet-sized prop for wooden marionette puppets (miniature, carefully "
              "crafted, slightly worn paint), plain seamless light-grey background, soft even light, sharp focus, nothing else in the picture, no hands.")
FIG_STYLE = ("Reference render of a wooden jointed marionette puppet with a glossy 3D toy look and visible wooden joints, plain seamless "
             "light-grey studio background, soft even studio light from the front, sharp focus. The puppet stays a stylised puppet, not a real human.")
NO_REAL = "No real brand names and no real logos."


def tail_cut(p, start_pat, end_pat, repl):
    m = re.search(start_pat + r".*?" + end_pat, p, re.S)
    return (p[:m.start()] + repl + p[m.end():]) if m else p


def convert(sec_id, title, uploads, prompt):
    kind, fig = "set", None
    if sec_id.startswith("3."):
        kind = "prop"
    elif sec_id.startswith("4."):
        kind = "band" if sec_id.startswith("4.6") else "costume"
        fig = FIG.get(".".join(sec_id.split(".")[:2]))
    p = prompt
    if kind == "set":
        p = tail_cut(p, r"Realistic 35mm film photo", r"not a painting\.", SET_STYLE)
    elif kind == "prop":
        p = re.sub(r"Not CGI, not illustration\.?", "", p)
        p = tail_cut(p, r"Product-style reference photo", r"no hands\.", PROP_STYLE)
        p = tail_cut(p, r"Realistic 35mm film photo", r"not a painting\.", SET_STYLE)
        p = p.replace("Realistic reference photo of", "Product-style reference photo of")
        p = "Everything is puppet-sized: " + p
    elif kind == "costume":
        name, label, sheet, desc = fig
        head = (f"Use {desc} (image 1 is its character sheet): exactly this wooden jointed marionette puppet, with the same body proportions, wooden joints and "
                f"wooden skin, face, hair or headwear and glossy 3D toy look as in the sheet. Draw ONE single picture of this puppet, not the sheet. ")
        p = re.sub(r"^Use the person .*?(?=Outfit for this picture only)", head, p, flags=re.S)
        p = tail_cut(p, r"Realistic reference photo of a real person", r"not a painting\.", FIG_STYLE)
        p = p.replace("so the chest tattoo is fully visible", "so the neckline is clearly visible").replace("so the tattooed arms are fully visible", "so the wooden arms are fully visible")
        p = re.sub(r"Keep \w+ [\w ]*?100% identical to the reference images, only the clothes change\.", "Keep the puppet 100% identical to the character sheet, only the clothes change.", p)
    else:  # Gruppe
        order = ", ".join(f"image {i + 1}: {FIG[k][3]}" for i, k in enumerate(["4.3", "4.2", "4.1", "4.5", "4.4"]))
        outdoor = "drau" in title.lower()
        p = (f"Show the five puppets from images 1 to 5 together, each exactly as in its own image (body, joints, face, hair and outfit identical), from left to right: {order}. "
             f"All five stand next to each other, full body, frontal, relaxed, {'wearing the outdoor outfits with jackets as in their images' if outdoor else 'in their indoor outfits as in their images'}. "
             f"No other characters, no other objects. {FIG_STYLE} {NO_REAL} Horizontal 16:9 format.")
    return kind, fig, p


def main(src, outdir):
    t = Path(src).read_text(encoding="utf-8")
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    items = []
    for m in re.finditer(r"^### (\d+(?:\.\d+)+) – (.+)$", t, re.M):
        j = t.find("\n### ", m.end()); sec = t[m.start(): j if j > 0 else len(t)]
        sav = re.search(r"\*\*Speichern als:\*\* `([^`]+)`", sec)
        up = re.search(r"\*\*Hochladen \((\d+)\):\*\*(.*)", sec)
        fmt = re.search(r"Format (\d+:\d+)", sec)
        code = re.search(r"```\n(.*?)```", sec, re.S)
        if not (sav and up and fmt and code):
            continue
        uploads = re.findall(r"`([^`]+)`", up.group(2))
        kind, fig, prompt = convert(m.group(1), m.group(2), uploads, code.group(1).strip())
        base = sav.group(1).split("\\")[-1]
        # Uploads: Personenbilder -> Puppenbogen; Ableitungen aus Planung bleiben (Dateinamen wie im Original)
        new_up = []
        if kind == "costume":
            new_up.append("Puppets\\" + fig[2])
            new_up += [u for u in uploads if "Kostueme" in u]          # z. B. Ganzkoerper drinnen als Basis
        elif kind == "band":
            new_up = [u for u in uploads if "Kostueme" in u]
        else:
            new_up = [u for u in uploads if "Referenzbilder" in u]
        items.append({"id": m.group(1), "title": m.group(2), "kind": kind, "figure": fig[0] if fig else None, "save": base,
                      "uploads": new_up, "format": fmt.group(1), "prompt": prompt})
    json.dump(items, open(out / "plan_puppen.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    head = ["# Video 07 – Referenzbild-Prompts im PUPPEN-STIL (Sets, Requisiten, Figuren)", "",
            "_Erzeugt von `scripts/make_puppet_plan.py` aus `REFERENZBILD-PROMPTS.md`; Struktur, IDs und Reihenfolge wie im Original._", "",
            "**Stil:** Holz-Marionetten in einer handgebauten Miniaturwelt (glaenzender 3D-Spielzeug-Look). Sets = Miniatur-Kulissen, Requisiten = puppengrosse Props, "
            "Figuren = Marionetten mit ihrem Charakterbogen als Referenz.", "",
            "## Zuordnung Band -> Puppen (Vorschlag, im Skript aenderbar)", "", "| Band | Puppe | Charakterbogen |", "|---|---|---|"]
    head += [f"| {v[0]} | {v[1]} | `Puppets\\{v[2]}` |" for v in FIG.values()]
    head += ["", "Nicht zugeordnet (Statisten/Gaeste): Afro-Jazz-Trompeter, rothaarige Puppensaengerin, Rasta-Marionette mit Mimik.", "",
             "**Empfehlung Engines (aus den Tests):** Figuren und Stil mit Qwen (1 Charakterbogen als Referenz); Sets/Requisiten mit Klein 9B; Gruppen mit vielen Figuren mit MiniMax H3 Image oder Klein 9B (max. 4 Referenzen). Kein `--realism`.", ""]
    body = []
    for it in items:
        body += [f"### {it['id']} – {it['title']}", "", f"**Speichern als:** `Referenzbilder_Puppen\\{it['save']}`  ",
                 f"**Hochladen ({len(it['uploads'])}):** " + (" · ".join(f"`{u}`" for u in it["uploads"]) or "keine"), "",
                 f"> Format {it['format']}. Typ: {it['kind']}" + (f", Figur: {it['figure']}" if it["figure"] else "") + ".", "", "```", it["prompt"], "```", ""]
    (out / "REFERENZBILD-PROMPTS_PUPPEN.md").write_text("\n".join(head + body), encoding="utf-8")
    from collections import Counter
    print(len(items), "Abschnitte", dict(Counter(i["kind"] for i in items)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
