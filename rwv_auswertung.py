"""Auswertung der vorgerechneten Messung: Sieger-Mengen, Trefferquoten, Cluster-Bootstrap, Kombinationen, Fehlgriffe, Empfindlichkeit.

Eingabe sind die Tabellen in `daten/` (erzeugt von `tools/rwv_tabellen.py` mit den Funktionen dieser Demo). Die Regel v1 (`rwv_regel.py`, eingefroren) und die
Auswertregel (`rwv_sieger.py`, eingefroren) werden hier nur aufgerufen.

Begriffe:
  Sieger-Menge   die anwendbaren Eingriffe, die die wahre Rückgabe wiederherstellen (Regret höchstens max(0,05; 2 % von |V*|); bei Lernzeit zusätzlich schnell genug).
  Treffer        die Empfehlung liegt in der Sieger-Menge; bei „KEINE“ (zwei Defekte, keine Einzelempfehlung) ist die Sieger-Menge leer.
  Zelle          ein Labyrinth mit einem Entwurf (Familie, Variante, Raster, Seed, p); Lerngruppe: 6 Labyrinthe mal 4 Läufe.
  Defekt, Kontrolle   die Zelle hat einen Defekt bzw. keinen (dort stimmt „nichts ändern“).
"""
import json
from collections import defaultdict
from functools import lru_cache

import numpy as np

import rwv_constants as C
import rwv_regel as RG
import rwv_rng as RNG
import rwv_sieger as SG
import rwv_zellen as Z

B_ZIEHUNGEN = 4000
VERFAHREN = ("Regel v1", "Regel B", "immer D0", "immer S0", "immer M0", "immer KEINE")
LERN_MASSE = ((1.5, 10.0), (1.25, 5.0), (2.0, 15.0))      # (Faktor, Zuschlag) des Sieger-Maßes „Median höchstens Faktor mal bester + Zuschlag“ (eingefroren: 1,5 und 10)


@lru_cache(maxsize=1)
def lade():
    """(exakte Zellen, Lerngruppen) beider Prüfmengen als Listen von Datensätzen mit Sieger-Menge, Block und Maßstäben."""
    ex_roh = json.load(open(C.DATEI_EXAKT, encoding="utf-8"))
    ln_roh = json.load(open(C.DATEI_LERN, encoding="utf-8"))["gruppen"] if _lern_da() else []
    ex = []
    for m in ("1", "2"):
        for z in ex_roh["mengen"][m]:
            var = _var(z["var"])
            S = SG.sieger_exakt(z)
            ex.append(dict(art="exakt", menge=int(m), block=Z.block_exakt(z["fam"], var), fam=z["fam"], var=var, R=z["R"], seed=z["seed"], p=z["p"], S=S,
                           A=sorted(z["rep"]), mass=SG.mass_ok_exakt(z), v1=z["v1"], b=z["b"], z=z))
    ln = []
    for g in ln_roh:
        var = _var(g["var"])
        S = SG.sieger_lern(g)
        ln.append(dict(art="lern", menge=g["menge"], block=Z.block_lern(g["fam"], var, g["menge"]), fam=g["fam"], var=var, R=g["R"], seed=0, p=g["p"], S=S,
                       A=sorted(g["rep"]), mass=SG.mass_ok_lern(g), v1=g["v1"], b=g["b"], z=g))
    return ex, ln


def _lern_da():
    import os
    return os.path.exists(C.DATEI_LERN)


def _var(v):
    return tuple(v) if isinstance(v, list) else v


def treffer(c, empfehlung) -> bool:
    """Treffer: die Empfehlung liegt in der Sieger-Menge; „KEINE“ trifft genau dann, wenn die Sieger-Menge leer ist."""
    return (not c["S"]) if empfehlung == "KEINE" else empfehlung in c["S"]


def _treffer_verfahren(c):
    return {"Regel v1": treffer(c, c["v1"]), "Regel B": treffer(c, c["b"]), "immer D0": bool(c["mass"]["D0"]), "immer S0": bool(c["mass"]["S0"]),
            "immer M0": "M0" in c["S"], "immer KEINE": not c["S"]}


def zaehle(cs):
    """Trefferzahl je Verfahren über die Zellen cs: {Verfahren: k}."""
    k = dict.fromkeys(VERFAHREN, 0)
    for c in cs:
        for n, ok in _treffer_verfahren(c).items():
            k[n] += int(ok)
    return k


def zufall(cs) -> float:
    """Erwartete Trefferquote, wenn man gleichverteilt unter den anwendbaren Eingriffen zieht (KEINE kommt dort nicht vor)."""
    return float(np.mean([len(set(c["S"]) & set(c["A"])) / len(c["A"]) for c in cs]))


def ohne_kombination(cs):
    return [c for c in cs if c["block"] != "Kombination"]


def boot(cl, seed=808):
    """cl: Liste (Treffer, n) je Cluster. 95-%-Bereich der Quote (2,5- und 97,5-%-Quantil) über 4000 Ziehungen mit Zurücklegen (SplitMix64, Strom DATEN)."""
    cl = np.asarray(cl, float)
    k = len(cl)
    if k < 2:
        return (float("nan"), float("nan"))
    idx = RNG.ganzzahl(seed, RNG.STROM_DATEN, np.arange(B_ZIEHUNGEN)[:, None], np.arange(k)[None, :], k)
    q = cl[idx, 0].sum(1) / cl[idx, 1].sum(1)
    return tuple(float(x) for x in np.percentile(q, [2.5, 97.5]))


def cluster(cs, f, key):
    d = defaultdict(lambda: [0, 0])
    for c in cs:
        d[key(c)][0] += int(bool(f(c)))
        d[key(c)][1] += 1
    return list(d.values())


def bootstrap_intervalle(cs, f):
    """(je Variante, je Variante und p, je Labyrinth): drei 95-%-Bereiche der Quote von f über cs."""
    return (boot(cluster(cs, f, lambda c: (c["fam"], str(c["var"])))),
            boot(cluster(cs, f, lambda c: (c["fam"], str(c["var"]), c["p"]))),
            boot(cluster(cs, f, lambda c: (c["R"], c["seed"]))))


def kopfzahl(cs):
    """Kopfzahl eines Satzes von Zellen (ohne Kombination): (Treffer, n, Quote, Bereiche, Zählung je Verfahren)."""
    cs = ohne_kombination(cs)
    k = sum(treffer(c, c["v1"]) for c in cs)
    return k, len(cs), k / len(cs), bootstrap_intervalle(cs, lambda c: treffer(c, c["v1"])), zaehle(cs)


def kombinationen(ex, menge=None):
    """Zwei Defekte zugleich: je Klasse und p die Zählungen. Rückgabe {(Klasse, p): dict(n, leer, v1, keine, b, nennt, genuegt, paar_leer, paar_ok)}."""
    out = {}
    for c in ex:
        if c["block"] != "Kombination" or (menge is not None and c["menge"] != menge):
            continue
        d = out.setdefault((c["fam"], c["p"]), dict(n=0, leer=0, v1=0, keine=0, b=0, nennt=0, genuegt=0, paar_leer=0, paar_ok=0))
        d["n"] += 1
        d["leer"] += int(not c["S"])
        d["v1"] += int(treffer(c, c["v1"]))
        d["keine"] += int(not c["S"])
        d["b"] += int(treffer(c, c["b"]))
        if c["v1"] != "KEINE":
            d["nennt"] += 1
            d["genuegt"] += int(c["v1"] in c["S"])
        if not c["S"] and "paar" in c["z"]:
            d["paar_leer"] += 1
            d["paar_ok"] += int(c["z"]["paar"])
    return out


def kombination_summe(ex, p=None, menge=None):
    k = kombinationen(ex, menge)
    s = dict(n=0, leer=0, v1=0, keine=0, b=0, nennt=0, genuegt=0, paar_leer=0, paar_ok=0)
    for (fam, pp), d in k.items():
        if p is None or pp == p:
            for key in s:
                s[key] += d[key]
    return s


def kombination_differenz(ex, p=None, menge=2):
    """Regel v1 minus konstante Antwort „KEINE“ (Treffer), Cluster-Bootstrap je Variante (nur eine Prüfmenge): (Differenz, n, (unten, oben))."""
    zp = [c for c in ex if c["block"] == "Kombination" and c["menge"] == menge and (p is None or c["p"] == p)]
    cl_v = cluster(zp, lambda c: treffer(c, c["v1"]), lambda c: (c["fam"], str(c["var"])))
    cl_k = cluster(zp, lambda c: not c["S"], lambda c: (c["fam"], str(c["var"])))
    arr = np.array([[a[0] - b[0], a[1]] for a, b in zip(cl_v, cl_k)], float)
    idx = RNG.ganzzahl(909, RNG.STROM_DATEN, np.arange(B_ZIEHUNGEN)[:, None], np.arange(len(arr))[None, :], len(arr))
    dq = arr[idx, 0].sum(1) / arr[idx, 1].sum(1)
    lo, hi = np.percentile(dq, [2.5, 97.5])
    return int(arr[:, 0].sum()), len(zp), (float(lo), float(hi))


def fehlgriffe(cs):
    """Fehlgriffe der Regel v1 (ohne Kombination) je (Familie, Variante, p): Liste der Zellen. Mehr-Regret je Zelle: Regret der Empfehlung minus kleinster Regret."""
    d = defaultdict(list)
    for c in cs:
        if c["block"] != "Kombination" and not treffer(c, c["v1"]):
            d[(c["fam"], c["var"], c["p"])].append(c)
    return d


def mehr_regret(c) -> float:
    rep = c["z"]["rep"]
    return rep.get(c["v1"] if c["v1"] != "KEINE" else "M0", rep["M0"]) - min(rep.values())


def toleranz_quote(ex, rel, ab, menge=None):
    """Quote der Regel v1 (exakte Zellen ohne Kombination), wenn „zulässig“ als Regret ≤ max(ab; rel · |V*|) gilt: (Treffer, n)."""
    k = n = 0
    for c in ohne_kombination(ex):
        if menge is not None and c["menge"] != menge:
            continue
        z = c["z"]
        tol = max(ab, rel * abs(z["vs"]))
        S = sorted(nm for nm, r in z["rep"].items() if r <= tol)
        n += 1
        k += (c["v1"] in S) if c["v1"] != "KEINE" else (not S)
    return k, n


def lern_sieger(g, faktor, plus):
    ok = {n: r for n, r in g["rep"].items() if SG._lern_ok(r, g["tol"])}
    if not ok:
        return []
    b = min(r["median"] for r in ok.values())
    return sorted(n for n, r in ok.items() if r["median"] <= faktor * b + plus)


def lern_treffer(ln, faktor, plus, menge=None):
    """Treffer der Regel v1 auf den Lerngruppen bei dem Sieger-Maß (faktor, plus): (Treffer, n)."""
    k = n = 0
    for c in ln:
        if menge is not None and c["menge"] != menge:
            continue
        S = lern_sieger(c["z"], faktor, plus)
        n += 1
        k += (not S) if c["v1"] == "KEINE" else (c["v1"] in S)
    return k, n
