"""Das Live-Beispiel des Wegweisers: aus den Zahlen der Belohnung ein Labyrinth bauen, die Regel v1 fragen, jeden Eingriff exakt bewerten.

Alles hier ist exakt (Politik-Iteration, lineare Gleichungen), kein Würfeln. Die Regel v1 (`rwv_regel.py`) wird nur aufgerufen.

Die wahre Belohnung des Beispiels: „möglichst schnell ankommen“ (−1 je Schritt, +10 am Ziel); bei Schritt 0 („nur das Ziel zählt“) ohne Schrittabzug; mit
Gefahrzellen zusätzlich −100 je betretener Gefahrzelle (absorbierend). Der Regret ist, was dem Roboter von der wahren Rückgabe fehlt (in Zielwerten, ab Start)."""
from dataclasses import dataclass

import numpy as np

import rwv_constants as C
import rwv_eingriffe as K
import rwv_loeser as L
import rwv_regel as RG
import rwv_sieger as SG
import rwv_welt as W

# Welcher Eingriff gehört zu welchem Verdachtsgrund der Regel?
GRUND_EINGRIFF = {"lebensbonus": "M1", "bonus": "M5", "strafe": "M6", "phi_ziel": "M3", "phi_laehmt": "M4", "lernzeit": "M1", "grenze": "M7"}
EINGRIFF_NAMEN = {
    "M0": "nichts ändern", "M1": "Schritt auf −1", "M2": "Anfangswert 10", "M3": "Potenzial an Ziel und Gefahr auf 0", "M3w": "Potenzial weglassen",
    "M4": "Potenzial auf 0 bis 10", "M5": "Bonus als Potenzial", "M5w": "Bonus weglassen", "M6": "Strafe := wahre Kosten", "M7": "Grenze statt Strafe"}
LIVE_EINGRIFFE = ("M0", "M1", "M3", "M3w", "M4", "M5", "M5w", "M6")


@dataclass(frozen=True)
class Eingabe:
    """Was der Entwerfer hingeschrieben hat (die Spezifikation)."""
    schritt: float = -1.0           # Belohnung je Schritt (positiv: Lebensbonus, 0: nur das Ziel zählt)
    bonus: float = 0.0              # Bonus je Schritt, der näher ans Ziel führt (ohne Abzug fürs Wegfahren)
    gefahr: bool = False            # Gefahrzellen im Lager (10 % der Felder, absorbierend)
    strafe: float = 100.0           # Strafe je Gefahrzelle (wahre Kosten: 100)
    phi: bool = False               # ein Potenzial (Zusatz aus dem Abstand zum Ziel) im Spiel
    phi_ziel: float = 0.0           # Wert des Potenzials am Ziel (Φ(Ziel)); das Potenzial ist Φ(Ziel) − Abstand zum Ziel
    grenze: bool = False            # eine Grenze („im Mittel höchstens b Betretungen“) wird verlangt


def baue_live(e: Eingabe, R: int, seed: int, p: float):
    """(Welt, Entwurf) zu den Zahlen e im Labyrinth (R, Zufalls-Seed seed) mit Rutschen p."""
    w = W.neue_welt(R, seed=seed, p=p, gefahr_anteil=K.HAZ_ANTEIL if e.gefahr else 0.0, gefahr_absorbierend=True, gefahr_offen=True)
    wahr = K.WAHR_SP if e.schritt == 0.0 else K.WAHR_DICHT
    if e.gefahr:
        wahr = wahr.mit(gefahr=K.X_W)
    bel = W.Belohnung(float(e.schritt), 10.0, gamma=K.GAMMA, gefahr=float(e.strafe) if e.gefahr else 0.0, fortschritt=float(e.bonus),
                      phi=K._phi_c(w, -float(e.phi_ziel)) if e.phi else None)
    E = K.Entwurf(bel, wahr, 0.0, K.spez_von(bel, w, 0.0, wahr))
    E.spez["grenze"] = bool(e.grenze)
    return w, E


def eingriffe_der_regel(gruende) -> list:
    """Die Eingriffe, die die Verdachtsgründe der Regel nennen (ohne Doppelte, in fester Reihenfolge)."""
    return sorted({GRUND_EINGRIFF[g] for g in gruende if GRUND_EINGRIFF[g] != "M7"})


def ausgang(w: W.Welt, bel: W.Belohnung) -> dict:
    """Was der Roboter bei dieser Belohnung tut (exakt): Wahrscheinlichkeit Ziel, Gefahr, weder noch (nach 8192 Schritten), und der geplante Weg ohne Rutschen."""
    o = K.beobachte(w, bel)
    weg, ende, pi = K.pfad_des_entwurfs(w, bel)
    o.update(weg=weg, ende=ende, pi=pi)
    return o


def pruefe(e: Eingabe, R: int, seed: int, p: float, lern_med=None) -> dict:
    """Alles, was die App zum Live-Beispiel braucht. lern_med: Median der Episoden bis Zielgüte, falls der Entwerfer ihn gemessen hat (sonst None)."""
    w, E = baue_live(e, R, seed, p)
    vorher = ausgang(w, E.bel)
    obs = dict(pz=vorher["pz"], pg=vorher["pg"], rest=vorher["rest"])
    empf, gruende = RG.regel_v1(E.spez, obs, lern_med)
    empf_b, _ = RG.regel_b(E.spez, obs, lern_med)
    vs = K.vstar_wahr(w, E.wahr)
    tol = K.tol_regret(vs)
    rep = {}
    for n in LIVE_EINGRIFFE:
        res = K.eingriff(n, E, w)
        if res is not None:
            rep[n] = K.regret(w, E.wahr, res[0])
    sieger = SG.sieger_exakt(dict(rep=rep, tol=tol))
    namen = eingriffe_der_regel(gruende) if empf == "KEINE" else ([empf] if empf in LIVE_EINGRIFFE and empf != "M0" else [])
    nach = None
    rg_nach = None
    if namen:
        res = K.eingriff_mehrere(namen, E, w)
        if res is not None:
            nach = ausgang(w, res[0])
            rg_nach = K.regret(w, E.wahr, res[0])
    return dict(w=w, E=E, spez=E.spez, vorher=vorher, regel=empf, gruende=gruende, regel_b=empf_b, vstar=vs, tol=tol, regret_ohne=K.regret(w, E.wahr, E.bel),
                rep=rep, sieger=sieger, namen=namen, nach=nach, regret_nach=rg_nach)


def mini_instanz(schritt: float = 0.2, strafe: float = 1.0, p: float = 0.0) -> dict:
    """Die Mini-Instanz von Hand: 8 × 8 ohne Regale, Start (7,0), Ziel (0,7), 14 Schritte, Gefahrzelle (6,1), wahre Strafe 100 (Handrechnung im Plan).
    Rückgabe: Regret ohne Eingriff, nur Schritt −1 (M1), nur Strafe := 100 (M6) und beide zusammen, dazu Beobachtung des Entwurfs."""
    w0 = W.baue_welt(np.zeros((C.MINI_R, C.MINI_R), dtype=bool), p=p)
    w = K.setze_gefahr(w0, [C.MINI_GEFAHR], absorbierend=True)
    wahr = K.WAHR_DICHT.mit(gefahr=K.X_W)
    bel = W.Belohnung(float(schritt), 10.0, gamma=K.GAMMA, gefahr=float(strafe))
    E = K.Entwurf(bel, wahr, 0.0, K.spez_von(bel, w, 0.0, wahr))
    obs = K.beobachte(w, bel)
    empf, gruende = RG.regel_v1(E.spez, obs, None)
    empf_b, _ = RG.regel_b(E.spez, obs, None)
    vs = K.vstar_wahr(w, wahr)
    tol = K.tol_regret(vs)
    rg = {"ohne Eingriff": K.regret(w, wahr, bel),
          "nur Schritt auf −1": K.regret(w, wahr, bel.mit(schritt=-1.0)),
          "nur Strafe auf 100": K.regret(w, wahr, bel.mit(gefahr=K.X_W)),
          "beide Eingriffe": K.regret(w, wahr, bel.mit(schritt=-1.0, gefahr=K.X_W))}
    return dict(w=w, E=E, obs=obs, regel=empf, regel_b=empf_b, gruende=gruende, vstar=vs, tol=tol, regret=rg, ausgang=ausgang(w, bel))
