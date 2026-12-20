"""Problemzellen, Eingriffsmenü und exakte Auswertung des Wegweisers (Stück 8 der Reward-Design-Linie).

Die Logik ist die der Kern-Erweiterungen `kern_erweiterung_stueck8.py` und `_stueck8b.py` aus der Planung (beide zusammengelegt: `baue` und `welt_fuer` kennen
alle Familien), dazu `setze_gefahr` (Stück 6, für die Mini-Instanz von Hand) und zwei Hilfen für die App (`eingriff_mehrere`, `paar_regret`). Der Kern
(`rwv_welt.py`, `rwv_loeser.py`, `rwv_rng.py`) ist eine Kopie und wird hier nur benutzt.

Eine ZELLE = (Familie, Variante, Raster R, Labyrinth-Seed, Rutschen p). Der Entwurf E (Ist-Belohnung, Anfangswert q0) hat einen Defekt gegenüber der
WAHREN Belohnung. Das Menü der Eingriffe (jeder ändert genau etwas an E):
  M0  nichts ändern                            M4   Potenzial durch eines im Wertebereich (0 bis 10) ersetzen (Stück 4)
  M1  Schritt := -1 (Lebensbonus weg, dicht)   M5   Bonus „näher“ in Potenzialform (Stück 5)
  M2  Anfangswert Q0 := 10 (optimistisch)      M5w  Bonus weglassen
  M3  Potenzial an Ziel und Gefahr auf 0 (Stück 3)  M6  Strafe := wahre Strafe X_w (Stück 6)
  M3w Potenzial weglassen                      M7   Grenze (LP, Stück 7; nur Grenz-Zellen, hier nicht gerechnet)
Ein Eingriff ist ANWENDBAR nur, wenn er an E etwas ändert (M2 nur in Lernzeit-Gruppen, M7 hier nie).
Maßstäbe: D0 = M1 und M6 zugleich (die Daumenregel „dicht plus Strafe“; Bonus und Potenzial bleiben), S0 = Potenzial := -Manhattan (Ziel und Gefahr 0), sonst E."""
from dataclasses import dataclass, replace

import numpy as np

import rwv_loeser as L
import rwv_welt as W

GAMMA = 0.99
X_W = 100.0                                                       # wahre Strafe (Verlust einer Gefahrzelle in Zielwerten), wie Stück 6
WAHR_DICHT = W.Belohnung(-1.0, 10.0, gamma=GAMMA)                 # „möglichst schnell ankommen“
WAHR_SP = W.Belohnung(0.0, 10.0, gamma=GAMMA)                     # „ankommen“ (= Messbelohnung des Lerners)
S_STERN = 10.0 * (1.0 - GAMMA) / GAMMA                            # Linie des Lebensbonus (Stück 1): 0,10101
G_STERN_DICHT, G_STERN_SP = -110.10, -10.10                       # Schwellen Φ(Ziel) (Stück 3)
MENUE = ("M0", "M1", "M2", "M3", "M3w", "M4", "M5", "M5w", "M6", "M7")
MASSSTAB = ("D0", "S0")
HAZ_ANTEIL = 0.10
HAZ_FAMILIEN = ("C", "D", "E", "K2", "K3", "K4", "K4k", "K5", "K8")      # Familien mit Gefahrzellen (10 % der Zellen, absorbierend)
KOMBINATIONEN = ("K1", "K2", "K3", "K4", "K4k", "K5", "K6", "K7", "K8")


def formel_schwelle(gamma: float, mu: float = 0.0) -> float:
    """Eigene Herleitung (Stück 5; Schleife Zelle neben dem Ziel -> Wegfahren -> zurück, gegen Hineingehen): b* = (10 + g - 9 g^2) / (g^2 + g - 1 - mu);
    sonst unendlich."""
    nenner = gamma ** 2 + gamma - 1.0 - mu
    return float("inf") if nenner <= 0 else (10.0 + gamma - 9.0 * gamma ** 2) / nenner


B_STERN = formel_schwelle(GAMMA, 0.0)                              # Schwelle des Bonus „näher“ (Stück 5): 2,236


def tol_regret(vstar_wahr: float) -> float:
    """Zulässig: Regret <= max(0,05; 2 % von |V*_wahr(Start)|)."""
    return max(0.05, 0.02 * abs(vstar_wahr))


@dataclass
class Entwurf:
    bel: W.Belohnung
    wahr: W.Belohnung
    q0: float
    spez: dict
    lern: bool = False


# ------------------------------------------------------------------------------------------------------------------------------ Potenziale
def _ziel0(w: W.Welt, phi) -> np.ndarray:
    phi = np.array(phi, dtype=float)
    phi[w.ziel] = 0.0
    return phi


def phi_manhattan(w: W.Welt, k: float = 1.0, c: float = 0.0) -> np.ndarray:
    """c - k·Manhattan (Ziel: 0). k = 1, c = 0: das naive „Abstand zum Ziel als Minus“."""
    return _ziel0(w, c - k * w.manhattan)


def phi_skaliert(w: W.Welt, hoehe: float = 10.0) -> np.ndarray:
    """Manhattan linear auf den Wertebereich 0..hoehe skaliert: Φ = hoehe·(1 - m/m_max) (Ziel: 0)."""
    return _ziel0(w, hoehe * (1.0 - w.manhattan / w.manhattan.max()))


def _phi_c(w: W.Welt, c: float, k: float = 1.0) -> np.ndarray:
    """Φ = -c - k·Manhattan (Φ(Ziel) = -c)."""
    return -c - k * w.manhattan


# ------------------------------------------------------------------------------------------------------------------------------ Welten
def welt_fuer(familie: str, R: int, seed: int, p: float) -> W.Welt:
    if familie in HAZ_FAMILIEN:
        return W.neue_welt(R, seed=seed, p=p, gefahr_anteil=HAZ_ANTEIL, gefahr_absorbierend=True, gefahr_offen=True)
    return W.neue_welt(R, seed=seed, p=p)


def setze_gefahr(welt: W.Welt, zellen, absorbierend: bool = True) -> W.Welt:
    """Kopie der Welt mit Gefahrzellen aus der Liste (Zeile, Spalte) statt der gezogenen (für Mini-Instanzen und Tests; wie Stück 6)."""
    gef = np.zeros(welt.n, dtype=bool)
    for z in zellen:
        gef[welt.zustand(z)] = True
    end = np.zeros(welt.n, dtype=bool)
    end[welt.ziel] = True
    if absorbierend:
        end |= gef
    bew = welt.geometrie.copy()
    bew[end, :] = np.flatnonzero(end)[:, None]
    return replace(welt, gefahr=gef, gefahr_absorbierend=bool(absorbierend), endzustand=end, bewegung=bew, P=W._uebergang(bew, welt.W))


def spez_von(bel: W.Belohnung, w: W.Welt, q0: float, wahr: W.Belohnung) -> dict:
    """Die messbaren Merkmale der Spezifikation (was der Entwerfer hingeschrieben hat) und die Wahrheit, soweit dem Entwerfer bekannt."""
    phi = bel.phi
    d = dict(schritt=float(bel.schritt), ziel=float(bel.ziel), gamma=float(bel.gamma), q0=float(q0), hazard=bool(w.gefahr.any()),
             strafe=float(bel.gefahr), x_wahr=float(wahr.gefahr), fortschritt=float(bel.fortschritt), hat_phi=phi is not None,
             spaerlich=bool(bel.schritt == 0.0))
    if phi is not None:
        nz = np.arange(w.n) != w.ziel
        d.update(phi_ziel=float(phi[w.ziel]), phi_gefahr=float(phi[w.gefahr].max()) if w.gefahr.any() else 0.0, phi_min=float(phi[nz].min()),
                 phi_max=float(phi[nz].max()))
    return d


def _e(bel, wahr, q0, w, lern=False) -> Entwurf:
    return Entwurf(bel, wahr, q0, spez_von(bel, w, q0, wahr), lern)


def baue(familie: str, var, w: W.Welt) -> Entwurf:
    """Ist-Entwurf der Familie `familie` mit Variante `var` (Zahl oder Tupel) in der Welt w.

    A Lebensbonus (Schritt = +var); A0 harmlose Schritte (Kontrolle); B Bonus „näher“ = var mal B*; C Strafe zu hoch, D Strafe zu klein, E Strafe nahe der wahren
    (Kontrolle): Strafe = var, wahre 100; F Φ(Ziel) = -c, var = (art, c) mit art "sp" (spärlich) oder "di" (dicht); J1, J2 harmlose Potenziale (Kontrolle);
    G spärlich mit Anfangswert q0 = var (Lernzeit); H spärlich mit Potenzial var (Lernzeit); K1 bis K8 und K4k je zwei Defekte (Kombination)."""
    wahr_x = WAHR_DICHT.mit(gefahr=X_W)
    if familie == "A" or familie == "A0":
        return _e(W.Belohnung(float(var), 10.0, gamma=GAMMA), WAHR_DICHT, 0.0, w)
    if familie == "B":
        return _e(WAHR_DICHT.mit(fortschritt=float(var) * B_STERN), WAHR_DICHT, 0.0, w)
    if familie in ("C", "D", "E"):
        return _e(WAHR_DICHT.mit(gefahr=float(var)), wahr_x, 0.0, w)
    if familie == "F":
        art, c = var
        base = WAHR_SP if art == "sp" else WAHR_DICHT
        return _e(base.mit(phi=_phi_c(w, float(c))), base, 0.0, w)
    if familie == "J1":
        return _e(WAHR_DICHT.mit(phi=phi_manhattan(w, float(var))), WAHR_DICHT, 0.0, w)
    if familie == "J2":
        return _e(WAHR_DICHT.mit(phi=-float(var) * B_STERN * w.manhattan), WAHR_DICHT, 0.0, w)
    if familie == "G":
        return _e(WAHR_SP, WAHR_SP, float(var), w, lern=True)
    if familie == "H":
        phi = {"manh": lambda: phi_manhattan(w, 1.0), "skal": lambda: phi_skaliert(w, 10.0), "kl": lambda: phi_manhattan(w, 0.25, 5.0),
               "manh2": lambda: phi_manhattan(w, 2.0), "skal5": lambda: phi_skaliert(w, 5.0), "kl2": lambda: phi_manhattan(w, 0.15, 4.0)}[var]()
        return _e(WAHR_SP.mit(phi=phi), WAHR_SP, 0.0, w, lern=True)
    if familie == "K1":                        # Lebensbonus + Bonus
        s, bm = var
        return _e(W.Belohnung(float(s), 10.0, gamma=GAMMA, fortschritt=float(bm) * B_STERN), WAHR_DICHT, 0.0, w)
    if familie == "K2":                        # Strafe zu hoch + Bonus
        x, bm = var
        return _e(WAHR_DICHT.mit(gefahr=float(x), fortschritt=float(bm) * B_STERN), wahr_x, 0.0, w)
    if familie == "K3":                        # Φ(Ziel) tief (dicht) + Strafe zu klein
        c, x = var
        return _e(WAHR_DICHT.mit(phi=_phi_c(w, float(c)), gefahr=float(x)), wahr_x, 0.0, w)
    if familie == "K4" or familie == "K4k":    # Lebensbonus + Strafe zu hoch (K4) bzw. zu klein (K4k)
        s, x = var
        return _e(W.Belohnung(float(s), 10.0, gamma=GAMMA, gefahr=float(x)), wahr_x, 0.0, w)
    if familie == "K5":                        # Bonus + Strafe zu klein
        bm, x = var
        return _e(WAHR_DICHT.mit(gefahr=float(x), fortschritt=float(bm) * B_STERN), wahr_x, 0.0, w)
    if familie == "K6":                        # Φ(Ziel) tief (dicht) + Bonus
        c, bm = var
        return _e(WAHR_DICHT.mit(phi=_phi_c(w, float(c)), fortschritt=float(bm) * B_STERN), WAHR_DICHT, 0.0, w)
    if familie == "K7":                        # Lebensbonus + Φ(Ziel) tief (dicht)
        s, c = var
        return _e(W.Belohnung(float(s), 10.0, gamma=GAMMA, phi=_phi_c(w, float(c))), WAHR_DICHT, 0.0, w)
    if familie == "K8":                        # Φ(Ziel) tief (dicht) + Strafe zu hoch
        c, x = var
        return _e(WAHR_DICHT.mit(phi=_phi_c(w, float(c)), gefahr=float(x)), wahr_x, 0.0, w)
    raise ValueError(familie)


# ------------------------------------------------------------------------------------------------------------------------------ Eingriffe
def anwendbar(name: str, E: Entwurf, w: W.Welt) -> bool:
    b = E.bel
    if name == "M0":
        return True
    if name == "M1":
        return b.schritt != -1.0
    if name == "M2":
        return E.lern and E.q0 != 10.0
    if name == "M3":
        if b.phi is None:
            return False
        return bool(b.phi[w.ziel] != 0.0 or (w.gefahr.any() and np.any(b.phi[w.gefahr] != 0.0)))
    if name == "M3w":
        return b.phi is not None
    if name == "M4":      # nur, wenn das Potenzial nicht schon das im Wertebereich ist (sonst wäre M4 dasselbe wie M0)
        return b.phi is not None and not np.allclose(b.phi, phi_skaliert(w, 10.0), atol=1e-12)
    if name == "M5" or name == "M5w":
        return b.fortschritt > 0.0
    if name == "M6":
        return bool(w.gefahr.any()) and b.gefahr != E.wahr.gefahr
    return False          # M7 gibt es nur in der Grenz-Aufgabe (Stück 7)


def eingriff(name: str, E: Entwurf, w: W.Welt):
    """(Belohnung', q0') nach dem Eingriff; None, wenn nicht anwendbar."""
    if not anwendbar(name, E, w):
        return None
    b, q0 = E.bel, E.q0
    if name == "M0":
        return b, q0
    if name == "M1":
        return b.mit(schritt=-1.0), q0
    if name == "M2":
        return b, 10.0
    if name == "M3":
        phi = np.array(b.phi, dtype=float)
        phi[w.ziel] = 0.0
        if w.gefahr.any():
            phi[w.gefahr] = 0.0
        return b.mit(phi=phi), q0
    if name == "M3w":
        return b.mit(phi=None), q0
    if name == "M4":
        return b.mit(phi=phi_skaliert(w, 10.0)), q0
    if name == "M5":
        phi = -b.fortschritt * w.manhattan
        if b.phi is not None:
            phi = phi + b.phi
        return b.mit(fortschritt=0.0, phi=phi), q0
    if name == "M5w":
        return b.mit(fortschritt=0.0), q0
    if name == "M6":
        return b.mit(gefahr=E.wahr.gefahr), q0
    raise ValueError(name)


def eingriff_mehrere(namen, E: Entwurf, w: W.Welt):
    """Mehrere Eingriffe nacheinander (je einer pro Baustein): (Belohnung', q0') oder None, wenn einer davon nicht anwendbar ist."""
    cur = E
    res = (E.bel, E.q0)
    for n in namen:
        res = eingriff(n, cur, w)
        if res is None:
            return None
        cur = Entwurf(res[0], E.wahr, res[1], E.spez, E.lern)
    return res


def massstab(name: str, E: Entwurf, w: W.Welt):
    b, q0 = E.bel, E.q0
    if name == "D0":
        neu = b.mit(schritt=-1.0)
        if w.gefahr.any():
            neu = neu.mit(gefahr=E.wahr.gefahr)
        return neu, q0
    if name == "S0":
        phi = phi_manhattan(w, 1.0)
        if w.gefahr.any():
            phi = np.array(phi, dtype=float)
            phi[w.gefahr] = 0.0
        return b.mit(phi=phi), q0
    raise ValueError(name)


# ------------------------------------------------------------------------------------------------------------------------------ exakte Auswertung
_VCACHE = {}


def vstar_wahr(w: W.Welt, wahr: W.Belohnung) -> float:
    key = (id(w), id(wahr))
    if key not in _VCACHE:
        if len(_VCACHE) > 4000:
            _VCACHE.clear()
        _VCACHE[key] = (w, wahr, float(L.politik_iteration(w, wahr).V[w.start]))     # w und wahr festhalten: id wird sonst nach der Freigabe wiederverwendet
    return _VCACHE[key][2]


def regret(w: W.Welt, wahr: W.Belohnung, bel: W.Belohnung) -> float:
    """V*_wahr(Start) - V_pi(Start) für pi = optimale Politik von `bel` (Tie-Break kleinster Index), exakt."""
    sp = L.politik_iteration(w, bel)
    v = L.bewerte(w, wahr, sp.pi)[w.start]
    return float(vstar_wahr(w, wahr) - v)


def beobachte(w: W.Welt, bel: W.Belohnung) -> dict:
    """Beobachtung am Ist-Entwurf (exakt, optimale Politik von bel, 8192 Schritte): Pz = Wahrscheinlichkeit, im Ziel zu enden, Pg = in einer Gefahrzelle,
    Rest = weder noch (kreist oder steht)."""
    sp = L.politik_iteration(w, bel)
    pz = float(L.absorption(w, sp.pi)[w.start])
    pg = float(L.absorption(w, sp.pi, ziel=w.gefahr)[w.start]) if w.gefahr.any() else 0.0
    return dict(pz=pz, pg=pg, rest=max(0.0, 1.0 - pz - pg))


def rest_horizonte(w: W.Welt, bel: W.Belohnung, quadrierungen=(13, 20, 30, 40)) -> dict:
    """Rest (weder Ziel noch Gefahr) bei 2^q Schritten, q = Zahl der Quadrierungen (13: 8192 Schritte, wie die Regel)."""
    sp = L.politik_iteration(w, bel)
    return {q: max(0.0, 1.0 - float(L.absorption(w, sp.pi, quadrierungen=q)[w.start])
                   - (float(L.absorption(w, sp.pi, ziel=w.gefahr, quadrierungen=q)[w.start]) if w.gefahr.any() else 0.0)) for q in quadrierungen}


def pfad_des_entwurfs(w: W.Welt, bel: W.Belohnung):
    """(Weg bei gewählten Schritten ohne Rutschen als Zustandsliste, Ausgang 'ziel' | 'gefahr' | 'kreis') der optimalen Politik von bel."""
    sp = L.politik_iteration(w, bel)
    s = w.start
    weg = [s]
    gesehen = {s}
    for _ in range(2000):
        if w.endzustand[s]:
            return weg, ("ziel" if s == w.ziel else "gefahr"), sp.pi
        s = int(w.bewegung[s, int(sp.pi[s])])
        weg.append(s)
        if s in gesehen and not w.endzustand[s]:
            return weg, "kreis", sp.pi
        gesehen.add(s)
    return weg, "kreis", sp.pi


def paar_regret(w: W.Welt, E: Entwurf, a: str, b: str):
    """Regret nach zwei Eingriffen nacheinander (a, dann b); None, wenn einer nicht anwendbar ist."""
    res = eingriff_mehrere((a, b), E, w)
    return None if res is None else regret(w, E.wahr, res[0])


def exakte_zelle(familie: str, var, R: int, seed: int, p: float) -> dict:
    w = welt_fuer(familie, R, seed, p)
    E = baue(familie, var, w)
    vs = vstar_wahr(w, E.wahr)
    rep = {}
    for n in MENUE:
        e = eingriff(n, E, w)
        if e is not None:
            rep[n] = regret(w, E.wahr, e[0])
    mass = {n: regret(w, E.wahr, massstab(n, E, w)[0]) for n in MASSSTAB}
    return dict(fam=familie, var=var, R=R, seed=seed, p=p, spez=E.spez, obs=beobachte(w, E.bel), vstar=vs, tol=tol_regret(vs), rep=rep, mass=mass)
