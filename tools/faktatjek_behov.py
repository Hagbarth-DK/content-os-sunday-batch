#!/usr/bin/env python3
"""Skal opslaget faktatjekkes? (SOP trin 4b, regler låst af Hagbarth 28/12-2026)

Reglerne står på "Faktatjek — kilder og påstande" i Notion. Scriptet finder kun de sætninger,
seeren hører eller læser, som nævner forskning, bruger et tal som bevis eller ligner et løfte
om helbredet. Alt andet (oplevelser, holdninger, råd, faglig viden) tjekkes ikke.

Brug:  python3 tools/faktatjek_behov.py < felter.json
Felter: Hook, Skærmtekst, Manuskript, Billedtekst (og evt. Helbredsløfte: sætninger, skribenten
selv har mærket, én pr. linje). Scene-teksterne er en kopi af manuskriptet og behøves ikke.

Svar:  "ingen"            -> Faktatjek = Ikke relevant, Faktatjek-aftryk = ingen
       "F-xxxxxxxxxx" + sætningerne -> tjek kun dem, medmindre de står som godkendt i Kildebanken
Aftrykket dækker kun de fundne sætninger, så rettelser i resten af teksten udløser ikke nyt tjek.
"""
import hashlib, json, re, sys

TAL = r"(?:\d[\d.,]*|en|to|tre|fire|fem|seks|syv|otte|ni|ti|tyve|hundrede)"
MOENSTRE = {
    "forskning": r"\bforsk(?:ning|er|ere|erne|eren|ningen)\w*|\bstudie\w*|\bundersøgelse\w*|\bmetaanalyse\w*"
                 r"|\bvidenskab\w*|\buniversitet\w*|\bforsøgsperson\w*|\b[\d.]+ deltagere\b"
                 r"|\bi (?:et|to|tre|flere|store?|nye?)(?: \w+)? forsøg\b(?! på)|\bforsøget (?:viste|med|fandt)|\bforsøg (?:viste|blandt|med (?:over|knap|næsten|cirka|\d|voksne|unge|studerende|mennesker))|\bforsøgene\b|\bi forsøg\b|\bonlineforsøg\w*",
    "tal som bevis": rf"\d[\d.,]*\s*(?:%|procent)|\b{TAL} ud af (?:{TAL})\b"
                     r"|\bhalvdelen af (?:os|dem|alle|danskerne|folk)\b|\b\d[\d.,]* gange så\b",
    "helbred": r"\bblodtryk\w*|\bkolesterol\w*|\bblodsukker\w*|\bdiabetes\w*|\bdemens\w*|\bkræft\b"
               r"|\bhjertesygdom\w*|\bdepression\w*|\bforebygge\w*|\bhelbrede\w*|\bkurere\w*",
}


def rens(felt, t):
    t = re.sub(r"<br\s*/?>", "\n", t or "")
    t = re.sub(r"\\([\[\]|_*])", r"\1", t)
    if felt == "Manuskript":  # billedbeskrivelser er ikke tekst, men grafikkens ord ses af seeren
        t = re.sub(r"\[GRAF\s*\|([^\]]*)\]", r"\1. ", t)
        t = re.sub(r"\[(?:AV|KLIP|SIT)\s*\|(?:[^\[\]]|\[[^\]]*\](?:\([^)]*\))?)*\]", " ", t)
    return t


def find(felter):
    """Liste af (slags, sætning) uden dubletter."""
    ud, set_ = [], set()
    for felt in ("Hook", "Skærmtekst", "Manuskript", "Billedtekst"):
        forrige = None  # sætningen lige efter en henvisning bærer tit selve fundet, så den tages med
        for s in re.split(r"(?<=[.!?])(?<!\bkl\.)(?<!\bca\.)(?<!\bfl\.)(?<!\ba\.)\s+|\n+", rens(felt, felter.get(felt))):
            s = re.sub(r"\s+", " ", re.sub(r"[*_]|</?i>", "", s)).strip()
            if not s:
                continue
            slags = next((k for k, m in MOENSTRE.items() if re.search(m, s, re.I)), None)
            tag = slags or ("hører til" if forrige == "forskning" else None)
            if tag and s.lower() not in set_:
                set_.add(s.lower()); ud.append((tag, s))
            forrige = slags
    for s in (felter.get("Helbredsløfte") or "").splitlines():
        if s.strip() and s.strip().lower() not in set_:
            set_.add(s.strip().lower()); ud.append(("helbred", s.strip()))
    return ud


def aftryk(fundne):
    if not fundne:
        return "ingen"
    return "F-" + hashlib.sha256("\n".join(sorted(s.lower() for _, s in fundne)).encode()).hexdigest()[:10]


if __name__ == "__main__":
    felter = json.load(sys.stdin)
    mangler = [f for f in ("Hook", "Manuskript", "Billedtekst") if f not in felter]
    if mangler:
        sys.exit("Mangler felt: " + ", ".join(mangler))
    fundne = find(felter)
    print(aftryk(fundne))
    for k, s in fundne:
        print(f"[{k}] {s}")
