"""Kennzahlen für App, README und Tests: alles, was die Seite über die vorgerechnete Messung sagt, aus `rwv_auswertung` gerechnet (eine Quelle)."""
from functools import lru_cache

import rwv_auswertung as A
import rwv_zellen as Z

VERF_NAMEN = {"Regel v1": "die Regel", "immer D0": "immer „dicht plus wahre Strafe“", "immer S0": "immer „Potenzial −Abstand“", "immer M0": "nichts ändern",
              "Regel B": "die Regel nur mit der Beobachtung"}


def _pct(k, n):
    return 100.0 * k / n if n else float("nan")


@lru_cache(maxsize=1)
def kern() -> dict:
    """Alle Zahlen der Seite. Schlüssel (Auswahl): beide, m1, m2 (Kopfzahl ohne Kombination: k, n, ci), zaehl_* (Treffer je Verfahren), p_*, komb_*, fehl_*, lern_*, tol_*, hor_*."""
    ex, ln = A.lade()
    out = {}
    alle = [c for c in ex + ln if c["block"] != "Kombination"]
    k, n, q, ci, z = A.kopfzahl(alle)
    out["beide"] = dict(k=k, n=n, quote=q, ci=ci, zaehl=z, zufall=A.zufall(A.ohne_kombination(alle)))
    for m in (1, 2):
        cs = [c for c in ex + ln if c["menge"] == m]
        k, n, q, ci, z = A.kopfzahl(cs)
        out[f"m{m}"] = dict(k=k, n=n, quote=q, ci=ci, zaehl=z)
    exe = A.ohne_kombination(ex)
    out["exakt"] = dict(n=len(exe), zaehl=A.zaehle(exe), kontrollen=sum(c["block"] == "Kontrolle" for c in exe),
                        defekt=A.zaehle([c for c in exe if c["block"] == "Defekt"]), defekt_n=sum(c["block"] == "Defekt" for c in exe),
                        kontrolle=A.zaehle([c for c in exe if c["block"] == "Kontrolle"]))
    out["lern_n"] = len(ln)
    out["lern"] = {m: A.lern_treffer(ln, 1.5, 10.0, m) for m in (1, 2)}
    out["lern"]["alle"] = A.lern_treffer(ln, 1.5, 10.0)
    out["lern_massspanne"] = {(f, pl): (A.lern_treffer(ln, f, pl), A.lern_treffer(ln, f, pl, 2)) for f, pl in A.LERN_MASSE}
    out["p"] = {p: A.zaehle([c for c in exe if c["p"] == p]) | dict(n=sum(c["p"] == p for c in exe)) for p in (0.0, 0.1, 0.2)}
    out["komb"] = {p: A.kombination_summe(ex, p) for p in (None, 0.0, 0.1, 0.2)}
    out["komb_klassen"] = A.kombinationen(ex)
    out["komb_diff"] = {p: A.kombination_differenz(ex, p, 2) for p in (None, 0.0, 0.1, 0.2)}
    out["fehl"] = A.fehlgriffe(ex)

    # „Defekt“ und „Kontrolle“ sind Marken der Konstruktion. Nach dem Ausgang getrennt: in welchen Zellen genügt „nichts ändern“ (M0 in der Sieger-Menge)?
    m0 = [c for c in exe if "M0" in c["S"]]
    nicht_m0 = [c for c in exe if "M0" not in c["S"]]
    out["ausgang"] = dict(m0_genuegt=len(m0), m0_regel=sum(A.treffer(c, c["v1"]) for c in m0), noetig=len(nicht_m0), noetig_regel=sum(A.treffer(c, c["v1"]) for c in nicht_m0),
                          kontrolle_noetig=sum(c["block"] == "Kontrolle" and "M0" not in c["S"] for c in exe), defekt_m0=sum(c["block"] == "Defekt" and "M0" in c["S"] for c in exe),
                          noetig_kontrolle_regel=sum(A.treffer(c, c["v1"]) for c in nicht_m0 if c["block"] == "Kontrolle"))
    kb = [c for c in ex if c["block"] == "Kombination"]
    out["komb_ausgang"] = dict(n=len(kb), leer=sum(not c["S"] for c in kb), m0=sum("M0" in c["S"] for c in kb), einzel=sum(bool(c["S"]) and "M0" not in c["S"] for c in kb))
    # Zellen der Prüfmenge 2, in denen irgendein Eingriff nahe an der Toleranz liegt (Abstand höchstens 1 % der Toleranz): Zählungen hängen dort an der Toleranz
    n2 = [c for c in ex if c["menge"] == 2]
    out["nahe_toleranz"] = dict(zellen=sum(any(abs(r - c["z"]["tol"]) <= 0.01 * c["z"]["tol"] for r in c["z"]["rep"].values()) for c in n2), n=len(n2))
    paare = {}
    for c in kb:
        for name, ok in c["z"].get("paare", {}).items():
            d = paare.setdefault((c["fam"], name), [0, 0])
            d[0] += int(ok)
            d[1] += 1
    out["paare"] = {k: tuple(v) for k, v in sorted(paare.items())}          # (Klasse, Paar) -> (Zellen, in denen das Paar die wahre Rückgabe herstellt; Zellen mit leerer Sieger-Menge)
    out["ueberschneidung"] = {m: Z.ueberschneidung(m) for m in (1, 2)}

    def zone(familien_werte):
        zs = [c for c in ex if (c["fam"], c["var"]) in familien_werte and c["p"] > 0]
        return sum(not A.treffer(c, c["v1"]) for c in zs), len(zs)

    out["zonen"] = dict(bonus=zone({("B", 0.6), ("B", 0.7)}), strafe=zone({("E", 60), ("E", 80), ("E", 150), ("E", 200), ("C", 250)}))     # (Fehlgriffe, Zellen mit p > 0)
    out["tol"] = {(rel, ab): (A.toleranz_quote(ex, rel, ab, 1), A.toleranz_quote(ex, rel, ab, 2)) for rel, ab in ((0.005, 0.02), (0.02, 0.05), (0.05, 0.1), (0.1, 0.2))}
    m1 = [c for c in ex if c["menge"] == 1]
    out["horizont"] = {q: sum((c["z"]["rest"]["13"] > 0.10) != (c["z"]["rest"][q] > 0.10) for c in m1) for q in ("20", "30", "40")}
    out["horizont_n"] = len(m1)
    return out


def quoten(block: str = "alle", p=None) -> dict:
    """Trefferzahlen je Verfahren (nur die exakten Zellen ohne Kombination beider Prüfmengen). block: 'alle', 'Defekt' oder 'Kontrolle'; p: None oder 0.0/0.1/0.2.
    Rückgabe {Verfahren: (k, n)}."""
    ex, _ = A.lade()
    cs = [c for c in A.ohne_kombination(ex) if (block == "alle" or c["block"] == block) and (p is None or c["p"] == p)]
    z = A.zaehle(cs)
    return {v: (z[v], len(cs)) for v in A.VERFAHREN}


@lru_cache(maxsize=1)
def k4k() -> dict:
    """Die Klasse „Lebensbonus + zu kleine Strafe“ (K4k, Prüfmenge 2), Variante Schritt 0,2 und Strafe 1: genügt der Schritt allein (M1)? Und das Paar M1 + M6 in der ganzen Klasse?"""
    ex, _ = A.lade()
    cs = [c for c in ex if c["fam"] == "K4k" and tuple(c["var"]) == (0.2, 1.0)]
    alle = [c for c in ex if c["fam"] == "K4k"]
    return dict(n=len(cs), m1_genuegt=sum("M1" in c["S"] for c in cs), m1_genuegt_p={p: sum("M1" in c["S"] for c in cs if c["p"] == p) for p in (0.0, 0.1, 0.2)},
                leer=sum(not c["S"] for c in cs), klasse_n=len(alle), klasse_leer=sum(not c["S"] for c in alle),
                klasse_paar_ok=sum(bool(c["z"].get("paar")) for c in alle if not c["S"]))


def lern_tabelle(p: float) -> list:
    """Die Lerngruppen (beide Prüfmengen) bei Rutschen p: je Gruppe eine Zeile mit Median der Episoden je Eingriff. Median 3000 = Obergrenze, nicht erreicht."""
    _, ln = A.lade()
    zeilen = []
    for c in sorted((c for c in ln if c["p"] == p), key=lambda c: (c["menge"], c["fam"], str(c["var"]), c["R"])):
        g = c["z"]
        zeilen.append(dict(menge=c["menge"], fam=c["fam"], var=c["var"], R=c["R"], block=c["block"], v1=c["v1"], sieger=c["S"],
                           median={n: r["median"] for n, r in g["rep"].items()}, abbrueche={n: r["abbrueche"] for n, r in g["rep"].items()}, n=g["rep"]["M0"]["n"]))
    return zeilen


@lru_cache(maxsize=1)
def lernseed() -> dict:
    """Die Gruppen der Lernzeit, in denen die Regel danebenlag, mit weiteren Lern-Seeds neu gelernt (`tools/rwv_tabellen.py lernseed`).
    Rückgabe: gruppen (Zahl der Fehlgriffs-Gruppen), seeds (die weiteren Lern-Seeds), treffer_je_seed {Seed: Treffer}, je_gruppe {(Prüfmenge, Nr.): [Treffer je Seed]},
    nie_treffer (Gruppen, die in keinem der Läufe trafen), immer_treffer (Gruppen, die in allen Läufen trafen)."""
    import json
    import os

    import rwv_constants as C
    if not os.path.exists(C.DATEI_LERNSEED):
        return {}
    gr = json.load(open(C.DATEI_LERNSEED, encoding="utf-8"))["gruppen"]
    je_gruppe = {}
    for g in gr:
        je_gruppe.setdefault((g["menge"], g["nr"]), []).append((g["seed_lern"], g["treffer"]))
    seeds = sorted({g["seed_lern"] for g in gr})
    return dict(gruppen=len(je_gruppe), seeds=seeds, treffer_je_seed={s: sum(g["treffer"] for g in gr if g["seed_lern"] == s) for s in seeds},
                je_gruppe={k: [t for _, t in sorted(v)] for k, v in je_gruppe.items()},
                nie_treffer=sum(not any(t for _, t in v) for v in je_gruppe.values()), immer_treffer=sum(all(t for _, t in v) for v in je_gruppe.values()))
