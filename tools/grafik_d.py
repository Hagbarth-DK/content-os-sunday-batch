#!/usr/bin/env python3
"""Grafik, lyd ved klip og sikker-zone-tjek til format D (visuel forklaring).

Idéer fra ContentSkills (vurdering 25/11-2026 i Notion); koden er skrevet her, intet er
kopieret (AGPL). Stilen følger Designsystemet: navy baggrund, hvid tekst, ét punkt i gul,
DejaVu Sans Bold (samme skrift som underteksterne).

Grafikken tegnes som ASS-undertekster oven på en navy flade med ffmpeg, så der ikke kræves
nye biblioteker ud over det, byg_reel.py allerede bruger.

Et GRAF-beat i byg_reel-konfigurationen får nøglen "graf" for at blive vist som fuld skærm:

  {"type": "GRAF", "text": "...", "graf": {"type": "trin", ...}}

Typer (tekst med *stjerner* bliver gul; "u" er udløserordet, der får elementet frem):
  keyword    {"ord": "Små *skridt*", "u": "skridt"}
  stort_tal  {"tal": 56, "fra": 0, "enhed": "dage", "tekst": "i stedet for 34", "u": "56"}
  trin       {"titel": "...", "punkter": [["Tekst", "u"], ...], "fremhaev": 2}   (højst 3 punkter)
  foer_efter {"titel": "...", "foer": ["Før", "34 dage", "u"], "efter": ["Efter", "56 dage", "u"]}
  kurve      {"titel": "...", "punkter": [["Uge 1", 10, "u"], ...], "fremhaev": 3, "enhed": "%"}

Brug alene (prøvebillede): python3 tools/grafik_d.py demo mappe/
"""
import os, re, subprocess, sys, tempfile

W, H, FPS = 1080, 1920, 25
NAVY = "0x1B2A41"
C_HVID = r"&HFFFFFF&"
C_GUL = r"&H3FD2FF&"
C_BLAA = r"&HBD8B5C&"      # blue (mørk variant #5C8BBD), linjer i diagrammer
C_DAEMP = r"&HC2B1A7&"     # ink-muted (mørk variant #A7B1C2)
GUL = r"{\c" + C_GUL + "}"
HVID = r"{\c" + C_HVID + "}"

# Instagrams sikre zone i 1080x1920 (ContentSkills-vurderingen 25/11-2026):
# top 220, bund 450, sider 35, højre kant x 945 under y 1160.
ZONE = {"top": 220, "bund": H - 450, "venstre": 35, "hoejre": W - 35, "knap_y": 1160, "knap_x": 945}
# Grafikkens eget felt: over underteksterne, inden for zonen.
FELT_TOP, FELT_BUND = 300, 1150

FONT_FIL = None
for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          os.path.expandvars(r"%WINDIR%\Fonts\DejaVuSans-Bold.ttf"),
          os.path.expanduser(r"~\AppData\Local\Microsoft\Windows\Fonts\DejaVuSans-Bold.ttf")):
    if os.path.exists(p):
        FONT_FIL = p
        break


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"Fejl: {' '.join(cmd[:6])} ...")
    return r.stdout


def asst(t):
    t = max(0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def norm(w):
    return re.sub(r"[^\wæøåÆØÅ]", "", str(w).lower())


def gul(text):
    """*ord* → gult ord."""
    return re.sub(r"\*(.+?)\*", lambda m: GUL + m.group(1) + HVID, str(text))


def ren(text):
    return str(text).replace("*", "")


_fonte = {}


def bredde(text, size):
    """Tekstens bredde i px (målt med skriften, ellers et forsigtigt skøn)."""
    text = ren(text)
    if FONT_FIL:
        try:
            from PIL import ImageFont
            f = _fonte.get(size) or _fonte.setdefault(size, ImageFont.truetype(FONT_FIL, size))
            return f.getlength(text)
        except Exception:
            pass
    return len(text) * size * 0.66


def tilpas(text, size, maks):
    """Størst mulige skriftstørrelse op til 'size', så teksten holder sig inden for 'maks' px."""
    while size > 36 and bredde(text, size) > maks:
        size -= 4
    return size


def boks_centreret(text, size, x, y_top, linjer=1):
    w = bredde(text, size)
    return (x - w / 2, y_top, x + w / 2, y_top + size * 1.2 * linjer)


# ---------- tidspunkter ----------

def udloeser_tider(graf_spec, ord, beat_start):
    """Tid (sek. fra beatets start) for hvert udløserord. ord = [{"n":..., "s":...}, ...]."""
    def tid(u, fallback):
        if u:
            for w in ord:
                if w["n"] == norm(u):
                    return max(0.0, w["s"] - beat_start)
        return fallback
    return tid


# ---------- de fem typer ----------

def _titel(ev, spec, t0, slut):
    if spec.get("titel"):
        ev.append((t0, slut, f"{{\\an8\\pos(540,{FELT_TOP})\\fs76\\c{C_DAEMP}\\fad(150,0)}}{gul(spec['titel'])}"))
        return [boks_centreret(spec["titel"], 76, 540, FELT_TOP)]
    return []


def keyword(spec, tid, d):
    t = tid(spec.get("u"), 0.15)
    if len(ren(spec["ord"]).split()) > 3:
        sys.stderr.write(f"Advarsel: keyword '{ren(spec['ord'])}' har over 3 ord; det bliver småt. Brug 1–3 ord.\n")
    tekst = gul(spec["ord"])
    fs = tilpas(spec["ord"], 150, 900)
    ev = [(t, d, f"{{\\an5\\pos(540,700)\\fs{fs}\\fad(80,0)\\fscx135\\fscy135\\t(0,180,\\fscx100\\fscy100)}}{tekst}")]
    return ev, [boks_centreret(spec["ord"], fs, 540, 700 - fs * 0.6)], [t]


def stort_tal(spec, tid, d):
    t = tid(spec.get("u"), 0.15)
    mål = float(spec["tal"]); fra = float(spec.get("fra", 0))
    dec = 0 if mål == int(mål) else 1
    def fmt(v):
        s = f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return s
    ev = []
    trin = 12
    for k in range(trin):
        v = fra + (mål - fra) * ((k + 1) / trin) ** 0.6
        a = t + k * 0.05
        b = t + (k + 1) * 0.05 if k < trin - 1 else d
        ev.append((a, b, f"{{\\an5\\pos(540,640)\\fs260\\c{C_GUL}}}{fmt(v)}"))
    bokse = [boks_centreret(fmt(mål), 260, 540, 480)]
    if spec.get("enhed"):
        ev.append((t, d, f"{{\\an5\\pos(540,820)\\fs90\\fad(150,0)}}{gul(spec['enhed'])}"))
        bokse.append(boks_centreret(spec["enhed"], 90, 540, 770))
    if spec.get("tekst"):
        t2 = tid(spec.get("u2"), t + 0.6)
        ev.append((t2, d, f"{{\\an5\\pos(540,960)\\fs64\\c{C_DAEMP}\\fad(150,0)}}{gul(spec['tekst'])}"))
        bokse.append(boks_centreret(spec["tekst"], 64, 540, 925))
    return ev, bokse, [t]


def trin(spec, tid, d):
    punkter = spec["punkter"][:3]
    fremh = spec.get("fremhaev")
    ev, tider = [], []
    bokse = _titel(ev, spec, 0.0, d)
    y = 470
    fs = min(tilpas(p[0], 110, 760) for p in punkter)   # samme størrelse på alle punkter
    for k, (tekst, u) in enumerate(punkter):
        t = tid(u, 0.15 + k * 0.5)
        tider.append(t)
        farve = C_GUL if fremh == k + 1 else C_HVID
        ev.append((t, d, f"{{\\an4\\pos(110,{y})\\fs110\\c{C_GUL}\\fad(120,0)\\move(80,{y},110,{y},0,160)}}{k + 1}"))
        ev.append((t, d, f"{{\\an4\\pos(230,{y})\\fs{fs}\\c{farve}\\fad(120,0)\\move(200,{y},230,{y},0,160)}}{gul(tekst)}"))
        bokse.append((80, y - 66, 230 + bredde(tekst, fs), y + 66))
        y += 230
    return ev, bokse, tider


def foer_efter(spec, tid, d):
    """Før øverst, efter nederst (stablet, så begge værdier kan stå stort på en telefon)."""
    ev = []
    bokse = _titel(ev, spec, 0.0, d)
    tider = []
    fs = min(tilpas(spec[s][1], 110, 900) for s in ("foer", "efter"))
    for side, y, farve in (("foer", 470, C_HVID), ("efter", 830, C_GUL)):
        label, vaerdi, u = spec[side]
        t = tid(u, 0.15 if side == "foer" else 0.9)
        tider.append(t)
        ev.append((t, d, f"{{\\an5\\pos(540,{y})\\fs84\\c{C_HVID}\\fad(150,0)}}{ren(label)}"))
        ev.append((t, d, f"{{\\an5\\pos(540,{y + 120})\\fs{fs}\\c{farve}\\fad(150,0)\\fscx120\\fscy120\\t(0,180,\\fscx100\\fscy100)}}{ren(vaerdi)}"))
        bokse.append(boks_centreret(label, 84, 540, y - 50))
        bokse.append(boks_centreret(vaerdi, fs, 540, y + 120 - fs * 0.6))
    # skillelinje mellem før og efter
    ev.append((0.0, d, f"{{\\an7\\pos(390,710)\\c{C_BLAA}\\bord0\\shad0\\p1}}m 0 0 l 300 0 l 300 4 l 0 4{{\\p0}}"))
    return ev, bokse, tider


def kurve(spec, tid, d):
    punkter = spec["punkter"]
    fremh = spec.get("fremhaev")
    ev = []
    bokse = _titel(ev, spec, 0.0, d)
    x0, x1, y0, y1 = 140, 940, 1000, 520          # graf-feltet (y0 = bund)
    vals = [float(p[1]) for p in punkter]
    lo, hi = min(0.0, min(vals)), max(vals) or 1.0
    xs = [x0 + (x1 - x0) * k / max(1, len(punkter) - 1) for k in range(len(punkter))]
    ys = [y0 - (y0 - y1) * (v - lo) / (hi - lo) for v in vals]
    tider = [tid(p[2] if len(p) > 2 else None, 0.2 + k * 0.45) for k, p in enumerate(punkter)]
    # akse
    ev.append((0.0, d, f"{{\\an7\\pos({x0 - 20},{y0 + 30})\\c{C_DAEMP}\\bord0\\shad0\\alpha&H60&\\p1}}m 0 0 l {x1 - x0 + 40} 0 l {x1 - x0 + 40} 3 l 0 3{{\\p0}}"))
    # linjen: tegnes frem og tilbage (nul-areal), så omridset bliver en streg; afsløres med \clip
    sti = " ".join(f"l {x:.0f} {y:.0f}" for x, y in zip(xs[1:], ys[1:]))
    tilbage = " ".join(f"l {x:.0f} {y:.0f}" for x, y in zip(reversed(xs[:-1]), reversed(ys[:-1])))
    tegning = f"m {xs[0]:.0f} {ys[0]:.0f} {sti} {tilbage}"
    ta, tb = tider[0], tider[-1] + 0.25
    ms = int((tb - ta) * 1000)
    ev.append((ta, d, f"{{\\an7\\pos(0,0)\\1a&HFF&\\3c{C_BLAA}\\bord6\\shad0\\clip(0,0,{xs[0]:.0f},{H})"
                      f"\\t(0,{ms},\\clip(0,0,{x1 + 20},{H}))\\p1}}{tegning}{{\\p0}}"))
    for k, (p, x, y, t) in enumerate(zip(punkter, xs, ys, tider)):
        farve = C_GUL if fremh == k + 1 else C_HVID
        størrelse = 70 if fremh == k + 1 else 46
        ev.append((t, d, f"{{\\an5\\pos({x:.0f},{y:.0f})\\fs{størrelse}\\c{farve}\\bord0\\fad(100,0)}}●"))
        ev.append((t, d, f"{{\\an8\\pos({x:.0f},{y0 + 50})\\fs44\\c{C_DAEMP}\\fad(100,0)}}{ren(p[0])}"))
        bokse.append(boks_centreret(p[0], 44, x, y0 + 50))
        if fremh == k + 1:
            v = f"{p[1]:g}".replace(".", ",") + spec.get("enhed", "")
            ev.append((t, d, f"{{\\an2\\pos({x:.0f},{y - 50:.0f})\\fs80\\c{C_GUL}\\fad(100,0)}}{v}"))
            bokse.append(boks_centreret(v, 80, x, y - 146))
    return ev, bokse, tider


TYPER = {"keyword": keyword, "stort_tal": stort_tal, "trin": trin, "foer_efter": foer_efter, "kurve": kurve}


# ---------- ASS og video ----------

def lav_ass(events):
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: G,DejaVu Sans,72,&H00FFFFFF,&H00FFFFFF,&H00412A1B,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    return hdr + "".join(f"Dialogue: 0,{asst(a)},{asst(b)},G,,0,0,0,,{t}\n" for a, b, t in events)


def graf_events(spec, ord, beat_start, d):
    """(events, bokse, tider) for ét graf-beat. Tider er sek. fra beatets start."""
    typ = spec.get("type")
    if typ not in TYPER:
        raise SystemExit(f"Fejl: ukendt graf-type '{typ}' (kendte: {', '.join(TYPER)})")
    return TYPER[typ](spec, udloeser_tider(spec, ord, beat_start), d)


def render_graf(spec, d, out, ord=(), beat_start=0.0, tmp=None):
    """Render et graf-klip på d sek. Returnerer (sti, bokse, tider)."""
    ev, bokse, tider = graf_events(spec, list(ord), beat_start, d)
    tmp = tmp or tempfile.mkdtemp(prefix="graf_")
    ass = os.path.join(tmp, os.path.basename(out) + ".ass")
    open(ass, "w", encoding="utf-8").write(lav_ass(ev))
    sub = ass.replace("\\", "/").replace(":", "\\:")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={NAVY}:s={W}x{H}:r={FPS}:d={d:.3f}",
         "-vf", f"subtitles='{sub}'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", out])
    return out, bokse, tider


# ---------- sikker zone ----------

def tjek_zone(bokse):
    """Fejl for bokse (x0, y0, x1, y1, navn) uden for Instagrams sikre zone."""
    fejl = []
    for b in bokse:
        x0, y0, x1, y1 = b[:4]
        navn = b[4] if len(b) > 4 else "tekst"
        if y0 < ZONE["top"]:
            fejl.append(f"{navn}: for højt (top {y0:.0f} < {ZONE['top']})")
        if y1 > ZONE["bund"]:
            fejl.append(f"{navn}: for lavt (bund {y1:.0f} > {ZONE['bund']}; app'ens knapper og billedtekst)")
        if x0 < ZONE["venstre"] or x1 > ZONE["hoejre"]:
            fejl.append(f"{navn}: for bred (x {x0:.0f}–{x1:.0f})")
        elif y1 > ZONE["knap_y"] and x1 > ZONE["knap_x"]:
            fejl.append(f"{navn}: under knapperne til højre (x {x1:.0f} > {ZONE['knap_x']} under y {ZONE['knap_y']})")
    return fejl


# ---------- lyd ved klip ----------

def _topniveau(path):
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"max_volume: (-?[\d.]+) dB", r.stderr)
    return float(m[-1]) if m else 0.0


def lav_lyde(tmp):
    """To korte lyde, lavet her (ingen licens): et blødt sus til billedskift og et pop til grafik.
    Begge bringes til top -6 dBFS, så niveauet i mix_lyd bestemmes ét sted."""
    sus0, pop0 = os.path.join(tmp, "sus0.wav"), os.path.join(tmp, "pop0.wav")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.35:c=pink:a=0.6:r=48000",
         "-af", "highpass=f=700,lowpass=f=5000,afade=t=in:d=0.12,afade=t=out:st=0.14:d=0.21",
         "-ac", "1", sus0])
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=660:d=0.09:r=48000",
         "-f", "lavfi", "-i", "sine=f=990:d=0.09:r=48000",
         "-filter_complex", "[0][1]amix=inputs=2,afade=t=out:st=0.02:d=0.07", "-ac", "1", pop0])
    ud = []
    for kilde in (sus0, pop0):
        mål = kilde.replace("0.wav", ".wav")
        run(["ffmpeg", "-y", "-i", kilde, "-af", f"volume={-6 - _topniveau(kilde):.2f}dB", mål])
        ud.append(mål)
    return tuple(ud)


def tynd_ud(events, afstand=1.2):
    """Hold mindst 'afstand' sek. mellem lyde, så de ikke tager over. events = [(t, art)]."""
    ud, sidst = [], -99.0
    for t, art in sorted(events):
        if t - sidst >= afstand:
            ud.append((t, art)); sidst = t
    return ud


def mix_lyd(tale, events, out, tmp, niveau_db=-14):
    """Læg lydene ind under talen. Talen røres ikke; effekterne dukkes, når der tales."""
    if not events:
        return None
    sus, pop = lav_lyde(tmp)
    kanaler = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                   "stream=channels", "-of", "csv=p=0", tale]).strip() or "1"
    lay = "stereo" if kanaler == "2" else "mono"
    args = ["ffmpeg", "-y", "-i", tale]
    fc = ["[0:a]asplit=2[tale][sc0]",
          f"[sc0]aresample=48000,aformat=channel_layouts={lay}[sc]"]
    navne = []
    for k, (t, art) in enumerate(events):
        args += ["-i", pop if art == "pop" else sus]
        ms = max(0, int(t * 1000))
        fc.append(f"[{k + 1}:a]aformat=channel_layouts={lay},adelay={ms}:all=1[e{k}]")
        navne.append(f"[e{k}]")
    g = 10 ** (niveau_db / 20)
    fc.append(f"{''.join(navne)}amix=inputs={len(navne)}:normalize=0,volume={g:.3f}[fx]")
    fc.append("[fx][sc]sidechaincompress=threshold=0.02:ratio=6:attack=5:release=300[fxd]")
    fc.append("[tale][fxd]amix=inputs=2:normalize=0:duration=first[ud]")
    args += ["-filter_complex", ";".join(fc), "-map", "[ud]", "-c:a", "pcm_s16le", out]
    run(args)
    return out


def maal_lyd(path):
    """Integreret loudness (LUFS) og true peak (dBTP) for den færdige fil."""
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(i[-1]) if i else None, float(p[-1]) if p else None)


# ---------- demo ----------

DEMO = [
    ("keyword", 2.6, {"type": "keyword", "ord": "Små *skridt*"}),
    ("stort_tal", 2.6, {"type": "stort_tal", "tal": 56, "fra": 34, "enhed": "dage", "tekst": "i stedet for *34*"}),
    ("trin", 3.2, {"type": "trin", "titel": "Når aftenen skrider", "punkter": [["Sæt en alarm", ""], ["Telefonen i køkkenet", ""], ["*Seng* kl. 22.30", ""]], "fremhaev": 3}),
    ("foer_efter", 3.0, {"type": "foer_efter", "titel": "Én dag sprunget over", "foer": ["Du tror", "Forfra", ""], "efter": ["Faktisk", "Næsten intet", ""]}),
    ("kurve", 3.2, {"type": "kurve", "titel": "Hvor meget sidder det?", "punkter": [["Uge 1", 10], ["Uge 4", 45], ["Uge 8", 70], ["Uge 12", 80]], "fremhaev": 4, "enhed": "%"}),
]


def demo(mappe):
    os.makedirs(mappe, exist_ok=True)
    for navn, d, spec in DEMO:
        out = os.path.join(mappe, f"graf_{navn}.mp4")
        _, bokse, _ = render_graf(spec, d, out)
        fejl = tjek_zone([(*b, navn) for b in bokse])
        stil = os.path.join(mappe, f"graf_{navn}.jpg")
        run(["ffmpeg", "-y", "-ss", f"{d - 0.2:.2f}", "-i", out, "-frames:v", "1", "-q:v", "3", stil])
        print(f"{navn:11s} {'OK' if not fejl else '; '.join(fejl)}  {out}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "demo":
        demo(sys.argv[2])
    else:
        print(__doc__)
