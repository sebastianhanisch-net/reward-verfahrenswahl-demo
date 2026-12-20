"""Erzeugt die vorgerechneten Tabellen des Wegweisers aus den Funktionen der Demo (kein Import aus der Planung).

    python tools/rwv_tabellen.py exakt     alle exakten Zellen beider Prüfmengen (1404 + 1584), rund eine Minute
    python tools/rwv_tabellen.py lern      alle 75 Lerngruppen (45 + 30, je 24 Läufe, Obergrenze 3000 Episoden), rund 50 Minuten; setzt nach Abbruch fort
    python tools/rwv_tabellen.py lern 0 1  nur die Gruppen 0 und 1 (zum Ausprobieren)

Ergebnis: `daten/rwv_exakt_kern1_seeds70000-90000.json` und `daten/rwv_lern_kern1_seeds70000-90000.json`. Die Zufallsquelle ist SplitMix64 (`rwv_rng.py`).
Gespeichert werden die Rohwerte je Zelle (Regret je Eingriff, Beobachtung, Rest bei 2^13, 2^20, 2^30 und 2^40 Schritten) und die Antworten der eingefrorenen Regel;
die Auswertung (Sieger-Mengen, Quoten, Bootstrap) rechnet `rwv_auswertung.py` beim Laden."""
import json
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import rwv_constants as C  # noqa: E402
import rwv_eingriffe as K  # noqa: E402
import rwv_lernzeit as LZ  # noqa: E402
import rwv_regel as RG  # noqa: E402
import rwv_sieger as SG  # noqa: E402
import rwv_zellen as Z  # noqa: E402

STELLEN = 9


def _r(x):
    return round(float(x), STELLEN)


def _rd(d):
    return {k: _r(v) for k, v in d.items()}


def exakter_satz(menge: int) -> list:
    out = []
    for fam, var, R, seed, p in Z.exakt_zellen(menge):
        w = K.welt_fuer(fam, R, seed, p)
        E = K.baue(fam, var, w)
        z = K.exakte_zelle(fam, var, R, seed, p)
        horizonte = K.rest_horizonte(w, E.bel)
        rec = dict(fam=fam, var=var, R=R, seed=seed, p=p, v1=RG.regel_v1(z["spez"], z["obs"], None)[0], b=RG.regel_b(z["spez"], z["obs"], None)[0],
                   v1q={str(q): RG.regel_v1(z["spez"], dict(pz=0.0, pg=0.0, rest=horizonte[q]), None)[0] for q in (20, 30, 40)},
                   vs=_r(z["vstar"]), tol=_r(z["tol"]), rep=_rd(z["rep"]), mass=_rd(z["mass"]), obs=_rd(z["obs"]), rest={str(q): _r(v) for q, v in horizonte.items()})
        if fam in Z.PASSEND:
            sieger = SG.sieger_exakt(dict(rep=z["rep"], tol=z["tol"]))
            if not sieger:       # kein Einzeleingriff genügt: stellt das passende Paar (je ein Eingriff gegen jeden der beiden Defekte) die wahre Rückgabe her?
                je_paar = {}
                for a, b in Z.PASSEND[fam]:
                    r = K.paar_regret(w, E, a, b)
                    je_paar[f"{a}+{b}"] = bool(r is not None and r <= z["tol"])
                rec["paare"] = je_paar                  # je passendes Paar: stellt es die wahre Rückgabe her?
                rec["paar"] = bool(any(je_paar.values()))
        out.append(rec)
    return out


def tabelle_exakt():
    t0 = time.time()
    res = {"kern": C.KERN_STAND, "seeds": C.SEEDS_STAND, "regel_sha256": C.REGEL_SHA256, "mengen": {}}
    for m in (1, 2):
        res["mengen"][str(m)] = exakter_satz(m)
        print(f"Prüfmenge {m}: {len(res['mengen'][str(m)])} Zellen, {time.time() - t0:.1f} s", flush=True)
    os.makedirs(C.DATEN, exist_ok=True)
    with open(C.DATEI_EXAKT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
    print("geschrieben:", C.DATEI_EXAKT, f"{os.path.getsize(C.DATEI_EXAKT) / 1e6:.2f} MB")


def lerngruppe(menge: int, nr: int) -> dict:
    fam, var, R, p, seeds, seed_lern = Z.lern_zellen(menge)[nr]
    t1 = time.time()
    g = LZ.lern_gruppe(fam, var, R, list(seeds), p, seed_lern=seed_lern)
    lm = g["rep"]["M0"]["median"]
    rec = dict(menge=menge, nr=nr, fam=fam, var=var, R=R, p=p, seed_lern=seed_lern, obs=_rd(g["obs"]), tol=_r(g["tol"]),
               v1=RG.regel_v1(g["spez"], g["obs"], lm)[0], b=RG.regel_b(g["spez"], g["obs"], lm)[0],
               rep={n: dict(median=r["median"], abbrueche=r["abbrueche"], n=r["n"], regret=_r(r["regret"])) for n, r in g["rep"].items()},
               mass={n: dict(median=r["median"], abbrueche=r["abbrueche"], n=r["n"], regret=_r(r["regret"])) for n, r in g["mass"].items()},
               zeit=round(time.time() - t1, 1))
    return rec


def tabelle_lern(nur=None):
    alle = [(m, nr) for m in (1, 2) for nr in range(len(Z.lern_zellen(m)))]
    vorhanden = {}
    if os.path.exists(C.DATEI_LERN):
        for r in json.load(open(C.DATEI_LERN, encoding="utf-8"))["gruppen"]:
            vorhanden[(r["menge"], r["nr"])] = r
    t0 = time.time()
    for i, (m, nr) in enumerate(alle):
        if nur is not None and i not in nur:
            continue
        if (m, nr) in vorhanden:
            continue
        vorhanden[(m, nr)] = lerngruppe(m, nr)
        print(f"Gruppe {i + 1}/{len(alle)} (Prüfmenge {m}, Nr. {nr}): {vorhanden[(m, nr)]['zeit']} s, gesamt {time.time() - t0:.0f} s", flush=True)
        res = {"kern": C.KERN_STAND, "seeds": C.SEEDS_STAND, "regel_sha256": C.REGEL_SHA256, "gruppen": [vorhanden[k] for k in sorted(vorhanden)]}
        os.makedirs(C.DATEN, exist_ok=True)
        with open(C.DATEI_LERN, "w", encoding="utf-8") as f:       # nach jeder Gruppe schreiben: ein Abbruch kostet nur die laufende Gruppe
            json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
    print("fertig:", len(vorhanden), "Gruppen", f"{time.time() - t0:.0f} s")


def tabelle_lernseed():
    """Die Lerngruppen, in denen die Regel danebenlag, mit den weiteren Lern-Seeds (C.LERNSEED_WEITERE) neu gelernt: wie stabil ist ein Fehlgriff? Setzt nach Abbruch fort."""
    gespeichert = json.load(open(C.DATEI_LERN, encoding="utf-8"))["gruppen"]
    fehl = []
    for g in gespeichert:
        S = SG.sieger_lern(g)
        if not ((not S) if g["v1"] == "KEINE" else g["v1"] in S):
            fehl.append(g)
    res = {"kern": C.KERN_STAND, "gruppen": []}
    if os.path.exists(C.DATEI_LERNSEED):
        res = json.load(open(C.DATEI_LERNSEED, encoding="utf-8"))
    fertig = {(r["menge"], r["nr"], r["seed_lern"]) for r in res["gruppen"]}
    t0 = time.time()
    for g in fehl:
        fam, var, R, p, seeds, _ = Z.lern_zellen(g["menge"])[g["nr"]]
        for sl in C.LERNSEED_WEITERE:
            if (g["menge"], g["nr"], sl) in fertig:
                continue
            neu = LZ.lern_gruppe(fam, var, R, list(seeds), p, seed_lern=sl)
            lm = neu["rep"]["M0"]["median"]
            v1 = RG.regel_v1(neu["spez"], neu["obs"], lm)[0]
            S = SG.sieger_lern(neu)
            res["gruppen"].append(dict(menge=g["menge"], nr=g["nr"], fam=fam, var=var, R=R, p=p, seed_lern=sl, v1=v1, S=S, treffer=bool((not S) if v1 == "KEINE" else v1 in S),
                                       median={n: r["median"] for n, r in neu["rep"].items()}, abbrueche={n: r["abbrueche"] for n, r in neu["rep"].items()}))
            with open(C.DATEI_LERNSEED, "w", encoding="utf-8") as f:
                json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
            print(f"Gruppe {g['menge']}/{g['nr']} Lern-Seed {sl}: Regel {v1}, Sieger {S}, Treffer {res['gruppen'][-1]['treffer']}, gesamt {time.time() - t0:.0f} s", flush=True)
    print("fertig:", len(res["gruppen"]), "Läufe", f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    teil = sys.argv[1] if len(sys.argv) > 1 else "exakt"
    if teil == "exakt":
        tabelle_exakt()
    elif teil == "lernseed":
        tabelle_lernseed()
    elif teil == "lern":
        tabelle_lern({int(a) for a in sys.argv[2:]} if len(sys.argv) > 2 else None)
    else:
        sys.exit("Aufruf: rwv_tabellen.py exakt | lern [Nr ...] | lernseed")
