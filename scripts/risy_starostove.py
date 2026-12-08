#!/usr/bin/env python3
"""Stáhne starosty obcí z RISY (risy.cz, Regionální informační servis MMR)
do risy_starostove.json. Obce bere z hranice.json (kód ČSÚ).

RISY nemá CORS, z prohlížeče se na něj aplikace nedostane, proto statický
soubor. Spouští se ručně (python3 scripts/risy_starostove.py) nebo workflow
„Starostové z RISY“. RISY uvádí jen starostu (+ telefon, e-mail), bez
místostarosty a bez data aktualizace."""
import html, json, re, sys, time, urllib.request, datetime, os

KOREN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
URL = "https://www.risy.cz/cs/vyhledavace/obce/detail?Zuj="

def hodnota(blk, popis):
    m = re.search(re.escape(popis) + r'.*?<div class="col-sm-8">(.*?)</div>', blk, re.S)
    if not m:
        return ""
    t = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))
    return re.sub(r"\s+", " ", t).strip()

def main():
    gj = json.load(open(os.path.join(KOREN, "hranice.json"), encoding="utf-8"))
    obce, chyby = {}, []
    for f in gj["features"]:
        kod, nazev = str(f["properties"]["kod"]), f["properties"].get("nazev", "")
        try:
            req = urllib.request.Request(URL + kod, headers={"User-Agent": "volby-starostove/1.0"})
            h = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        except Exception as e:
            chyby.append(nazev); print("chyba", kod, nazev, e, file=sys.stderr); continue
        i = h.find('class="starosta row"')
        blk = h[i:i + 4000] if i >= 0 else ""
        jm = hodnota(blk, "Starosta")
        if jm:
            obce[kod] = {"nazev": nazev, "starosta": jm,
                         "tel": hodnota(blk, "Telefon:"), "email": hodnota(blk, "E-mail:")}
        time.sleep(0.3)
    out = {"zdroj": "risy.cz", "stazeno": datetime.date.today().isoformat(), "obce": obce}
    with open(os.path.join(KOREN, "risy_starostove.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("Staženo", len(obce), "starostů z", len(gj["features"]), "obcí; chyby:", chyby)
    if not obce:
        sys.exit(1)

if __name__ == "__main__":
    main()
