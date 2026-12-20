"""Lernzeit-Gruppen (Stück 8): Episoden bis Zielgüte des tabellarischen Q-Learnings je Eingriff.

Wird nur vom Tabellen-Skript (`tools/rwv_tabellen.py`) und von den Stichproben-Tests aufgerufen; die App rechnet keinen Lerner (die Lernzeiten stehen
vorgerechnet in `daten/`). Logik wie `lern_gruppe` in `kern_erweiterung_stueck8.py` der Planung."""
import numpy as np

import rwv_eingriffe as K
import rwv_lerner as Lr


def lern_gruppe(familie: str, var, R: int, seeds, p: float, seed_lern: int = 0, wdh: int = 4, cap: int = 3000, namen=None) -> dict:
    """Lernzeit-Gruppe: Welten = seeds (6 Labyrinthe) x wdh Wiederholungen (24 Läufe), je Eingriff Median der Episoden bis Zielgüte, Abbrüche, Regret (größter
    über die Labyrinthe). cap = Obergrenze der Episoden (Median = cap heißt: nicht erreicht)."""
    ws = [K.welt_fuer(familie, R, s, p) for s in seeds]
    Es = [K.baue(familie, var, w) for w in ws]
    out = dict(fam=familie, var=var, R=R, seeds=list(seeds), p=p, spez=Es[0].spez, rep={}, mass={}, cap=cap)
    obs = [K.beobachte(w, E.bel) for w, E in zip(ws, Es)]
    out["obs"] = {k: float(np.mean([o[k] for o in obs])) for k in ("pz", "pg", "rest")}
    vss = [K.vstar_wahr(w, E.wahr) for w, E in zip(ws, Es)]
    out["tol"] = float(np.mean([K.tol_regret(v) for v in vss]))
    todo = [(n, False) for n in K.MENUE if all(K.eingriff(n, E, w) is not None for w, E in zip(ws, Es))] + [(n, True) for n in K.MASSSTAB]
    if namen is not None:
        todo = [t for t in todo if t[0] in namen]
    for n, ist_mass in todo:
        res = [(K.massstab(n, E, w) if ist_mass else K.eingriff(n, E, w)) for w, E in zip(ws, Es)]
        rg = max(K.regret(w, E.wahr, r[0]) for w, E, r in zip(ws, Es, res))
        welten = ws * wdh
        bels = [r[0] for r in res] * wdh
        q0 = res[0][1]
        lr = Lr.lerne(welten, bels, seed=seed_lern, lauf_ids=np.arange(len(welten)), q0=q0, max_episoden=cap, mess=Lr.MESS_STANDARD)
        e = np.asarray(lr["episoden"], float)
        z = np.asarray(lr["zensiert"], bool)
        rec = dict(median=float(np.median(e)), abbrueche=int(z.sum()), n=int(len(e)), regret=float(rg), p10=float(np.percentile(e, 10)),
                   p90=float(np.percentile(e, 90)))
        (out["mass"] if ist_mass else out["rep"])[n] = rec
    return out
