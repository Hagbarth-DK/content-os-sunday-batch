# Tegner storyboard til format D: rigtige fuldskærmsgrafikker (grafik_d) i stedet for skitser. Engangsscript til testopslaget 19/12-2026.
import json, os, sys, subprocess, tempfile
sys.path.insert(0, "/home/claude/content-os-sunday-batch/tools")
import tegn_tavle as T, grafik_d as G
from PIL import Image
SPEC = {
 2: {"type":"keyword","ord":"Stadig i *sofaen*","u":"sofaen"},
 4: {"type":"keyword","ord":"*Hvornår*?","u":"hvornår"},
 5: {"type":"keyword","ord":"Om aftenen, *træt*","u":"træt"},
 6: {"type":"keyword","ord":"Sofaen *vinder*","u":"vinder"},
 8: {"type":"trin","titel":"Din sætning","punkter":[["Kommer *hjem*","hjem"],["*Skoene* på","skoene"]],"fremhaev":2},
 9: {"type":"keyword","ord":"Til *en anden*","u":"anden"},
 10:{"type":"foer_efter","titel":"Hvornår du beslutter","foer":["Før","om aftenen","aftenen"],"efter":["Nu","på *forhånd*","forhånd"]},
 11:{"type":"keyword","ord":"En bedre *plan*","u":"plan"},
}
json.dump({str(k):v for k,v in SPEC.items()}, open("/home/claude/content-os-sunday-batch/storyboard/2026-12-19/graf_spec.json","w"), ensure_ascii=False, indent=1)
tmp = tempfile.mkdtemp()
stills = {}
fejl_alle = []
for k, spec in SPEC.items():
    d = 3.0
    out = os.path.join(tmp, f"g{k}.mp4")
    _, bokse, _ = G.render_graf(spec, d, out)
    fejl = G.tjek_zone([(*b, f"beat {k}") for b in bokse]); fejl_alle += fejl
    jp = os.path.join(tmp, f"g{k}.jpg")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-ss","2.8","-i",out,"-frames:v","1","-q:v","2",jp], check=True)
    stills[k] = Image.open(jp).convert("RGB").resize((T.W, T.H))
print("Sikker zone:", "OK" if not fejl_alle else fejl_alle)
orig = T.tegn_beat
def tegn(p, i, beat, forrige_look=None):
    if beat[0] == "GRAF" and (i+1) in stills:
        return stills[i+1].copy()
    return orig(p, i, beat, forrige_look)
T.tegn_beat = tegn
T.main("/home/claude/content-os-sunday-batch/storyboard/2026-12-19/opslag.json", "/home/claude/content-os-sunday-batch/storyboard/2026-12-19")
