"""Faktatjek-aftryk (SOP trin 2c og 6b, 12/12-2026).
Læser en storyboard-rækkes felter som JSON på stdin og skriver et kort aftryk af teksten,
der kan bære påstande. Kamera-kode og look på AV-beats tæller ikke med.
Brug: echo '{"Hook": "...", ...}' | python3 tools/faktatjek_aftryk.py
"""
import hashlib, json, re, sys
FELTER = ["Hook", "Skærmtekst", "Manuskript", "Billedtekst"] + [f"Scene {i} – tekst" for i in range(1, 11)]
def norm(k, v):
    v = (v or "").strip()
    if k == "Manuskript":  # kamera-kode og look på AV-beats er teknik, ikke påstand
        v = "\n".join(re.sub(r"^\[AV \|[^\]]*\]\]?[^\]]*\]\s*", "", l.strip()) if l.strip().startswith("[AV |") else l.strip() for l in v.splitlines())
    return re.sub(r"[ \t]+", " ", v)
f = json.load(sys.stdin)
print(hashlib.sha256("\n|\n".join(norm(k, f.get(k)) for k in FELTER).encode()).hexdigest()[:12])
