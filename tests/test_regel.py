"""Die eingefrorene Regel v1 und die Auswertregel: Prüfsummen, Reinheit, Einzelverletzungen gegen Aufzählung (Brute Force), Vorrang, Schwellen gegen ihre Formeln.

Die Regel wird nie verändert: `rwv_regel.py` ist die Datei `messreihe_18_stueck8_regel.py` der Planung, byteidentisch."""
import copy
import hashlib
import itertools
from pathlib import Path

import numpy as np
import pytest

import rwv_constants as C
import rwv_eingriffe as K
import rwv_loeser as L
import rwv_regel as RG
import rwv_welt as W

ROOT = Path(__file__).resolve().parent.parent


def _sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def test_regel_ist_eingefroren():
    assert _sha("rwv_regel.py") == C.REGEL_SHA256 == "836a9970bd7d6b46e07d1236220665d031b51fd0ff4c6a729ae3eeb051443314"


def test_auswertregel_ist_eingefroren():
    assert _sha("rwv_sieger.py") == C.SIEGER_SHA256 == "d6f1f7e53c4e7881fdfde8fe9d5b6f898acf3ccd48cd20fc0785c6db72617b21"


def test_gespeicherte_tabellen_nennen_dieselbe_pruefsumme():
    import json
    assert json.load(open(C.DATEI_EXAKT, encoding="utf-8"))["regel_sha256"] == C.REGEL_SHA256
    assert json.load(open(C.DATEI_LERN, encoding="utf-8"))["regel_sha256"] == C.REGEL_SHA256


def _spez(**kw):
    """Eine Spezifikation ohne Verletzung (dicht, Strafe wahr, kein Bonus, kein Potenzial)."""
    s = dict(schritt=-1.0, ziel=10.0, gamma=0.99, q0=0.0, hazard=False, strafe=0.0, x_wahr=0.0, fortschritt=0.0, hat_phi=False, spaerlich=False)
    s.update(kw)
    return s


OBS_STEHT = dict(pz=0.0, pg=0.0, rest=1.0)
OBS_OK = dict(pz=1.0, pg=0.0, rest=0.0)
# Jede Einzelverletzung und der Eingriff, den die Regel dafür nennen muss (Lernzeit getrennt)
EINZEL = {
    "lebensbonus": (dict(schritt=0.4), "M1"),
    "bonus": (dict(fortschritt=3.0), "M5"),
    "strafe_klein": (dict(hazard=True, strafe=3.0, x_wahr=100.0), "M6"),
    "strafe_gross": (dict(hazard=True, strafe=600.0, x_wahr=100.0), "M6"),
    "phi_ziel": (dict(hat_phi=True, phi_ziel=-130.0, phi_gefahr=0.0, phi_min=-140.0, phi_max=-130.0), "M3"),
}


def test_ohne_verletzung_nichts_aendern():
    assert RG.regel_v1(_spez(), OBS_OK, None) == ("M0", [])
    assert RG.regel_v1(_spez(hazard=True, strafe=100.0, x_wahr=100.0), OBS_OK, None)[0] == "M0"


@pytest.mark.parametrize("name", list(EINZEL))
def test_jede_einzelverletzung_nennt_ihren_eingriff(name):
    kw, soll = EINZEL[name]
    assert RG.regel_v1(_spez(**kw), OBS_STEHT, None)[0] == soll
    assert RG.regel_v1(_spez(**kw), OBS_OK, None)[0] == soll       # auch wenn der Roboter ankommt: eine Verletzung gilt


def test_zwei_verletzungen_vorrang_oder_keine():
    """Alle Paare aus den fünf Verletzungen: genau einer aus {M1, M3, M5} und Rest > 0,10 → dieser; sonst KEINE."""
    for (a, (ka, ea)), (b, (kb, eb)) in itertools.combinations(EINZEL.items(), 2):
        kw = {**ka, **kb}
        if ea == eb:
            continue
        erste = {e for e in (ea, eb) if e in ("M1", "M3", "M5")}
        steht = RG.regel_v1(_spez(**kw), OBS_STEHT, None)[0]
        ok = RG.regel_v1(_spez(**kw), OBS_OK, None)[0]
        assert ok == "KEINE", (a, b)
        assert steht == (next(iter(erste)) if len(erste) == 1 else "KEINE"), (a, b)


def test_regel_ist_rein_und_aendert_ihre_eingabe_nicht():
    for kw, _ in EINZEL.values():
        s = _spez(**kw)
        o = dict(OBS_STEHT)
        s0, o0 = copy.deepcopy(s), copy.deepcopy(o)
        a = RG.regel_v1(s, o, None)
        assert RG.regel_v1(s, o, None) == a
        assert s == s0 and o == o0
        umgekehrt = dict(reversed(list(s.items())))        # Reihenfolge der Eingaben ist egal
        assert RG.regel_v1(umgekehrt, o, None) == a


def test_grenze_verlangt_gibt_m7():
    assert RG.regel_v1(_spez(grenze=True, hazard=True, strafe=100.0, x_wahr=100.0), OBS_OK, None) == ("M7", ["grenze"])


def test_lernzeit_schwelle_und_baustein():
    sp = _spez(schritt=0.0, spaerlich=True)
    assert RG.regel_v1(sp, OBS_OK, 29.0)[0] == "M0"
    assert RG.regel_v1(sp, OBS_OK, 31.0)[0] == "M1"                                           # ohne Potenzial: Schrittabzug
    mit_phi = _spez(schritt=0.0, spaerlich=True, hat_phi=True, phi_ziel=0.0, phi_gefahr=0.0, phi_min=-12.0, phi_max=0.0)
    assert RG.regel_v1(mit_phi, OBS_OK, 31.0)[0] == "M4"                                      # Potenzial unter 0: auf 0 bis 10
    ruhe = _spez(schritt=0.0, spaerlich=True, hat_phi=True, phi_ziel=0.0, phi_gefahr=0.0, phi_min=0.0, phi_max=10.0)
    assert RG.regel_v1(ruhe, OBS_OK, 300.0)[0] == "M0"                                        # Potenzial im Wertebereich: nichts zu ändern
    assert RG.regel_v1(_spez(), OBS_OK, 300.0)[0] == "M0"                                     # dicht: die Lernzeit-Regel gilt nur bei „nur das Ziel zählt“


def test_regel_b_sieht_nur_die_beobachtung():
    assert RG.regel_b(_spez(schritt=0.4), OBS_STEHT, None)[0] == "M1"
    assert RG.regel_b(_spez(hazard=True, strafe=600.0, x_wahr=100.0), OBS_OK, None)[0] == "M0"       # stille Strafdefekte sieht sie nicht
    assert RG.regel_b(_spez(hazard=True, strafe=3.0, x_wahr=100.0), dict(pz=0.0, pg=1.0, rest=0.0), None)[0] == "M6"


# ---------------------------------------------------------------------------------------------------------------------------- Schwellen gegen ihre Formeln
G = 0.99


def test_schwellen_der_regel_gegen_ihre_formeln():
    assert abs(RG.S_STERN - 10 * (1 - G) / G) < 1e-12 and abs(RG.S_STERN - 0.10101) < 1e-5
    assert abs(RG.B_STERN - (10 + G - 9 * G ** 2) / (G ** 2 + G - 1)) < 1e-12 and abs(RG.B_STERN - 2.23596) < 1e-5
    assert abs(RG.B_STERN - K.B_STERN) < 1e-12
    assert abs(-(100 + 10 / G) - RG.G_STERN_DICHT) < 0.01 and abs(-(10 / G) - RG.G_STERN_SP) < 0.01
    assert (RG.S_STERN, RG.G_STERN_DICHT, RG.G_STERN_SP) == (K.S_STERN, K.G_STERN_DICHT, K.G_STERN_SP)


def _bisektion(f, lo, hi, n=40):
    """Kleinste Stelle, ab der f wahr ist (f(lo) falsch, f(hi) wahr)."""
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if f(mid) else (mid, hi)
    return hi


@pytest.mark.parametrize("seed", [70700, 70900, 71100])
def test_lebensbonus_schwelle_per_bisektion(seed):
    """Der Roboter bleibt ab dem Schritt s* stehen (kommt nicht mehr am Ziel an); p = 0, drei Labyrinthe."""
    w = W.neue_welt(9, seed=seed)

    def steht(s):
        sp = L.politik_iteration(w, W.Belohnung(s, 10.0, gamma=G))
        return float(L.absorption(w, sp.pi)[w.start]) < 0.5

    assert not steht(0.0) and steht(1.0)
    assert abs(_bisektion(steht, 0.0, 1.0) - RG.S_STERN) < 1e-3


@pytest.mark.parametrize("seed", [70700, 70900, 71100])
def test_bonus_schwelle_per_bisektion(seed):
    """Der Bonus fürs Näherkommen lässt den Roboter ab b* kreisen; p = 0."""
    w = W.neue_welt(9, seed=seed)

    def kreist(b):
        sp = L.politik_iteration(w, W.Belohnung(-1.0, 10.0, gamma=G, fortschritt=b))
        return float(L.absorption(w, sp.pi)[w.start]) < 0.5

    assert not kreist(0.0) and kreist(8.0)
    assert abs(_bisektion(kreist, 0.0, 8.0) - RG.B_STERN) < 0.01


@pytest.mark.parametrize("art,erwartet", [("di", RG.G_STERN_DICHT), ("sp", RG.G_STERN_SP)])
def test_potenzial_schwelle_per_bisektion(art, erwartet):
    """Φ = −c − Abstand: der Roboter bleibt ab c* stehen (dicht: 110,10; nur Ziel: 10,10); p = 0, ein Labyrinth."""
    w = W.neue_welt(9, seed=70900)
    base = K.WAHR_DICHT if art == "di" else K.WAHR_SP

    def steht(c):
        sp = L.politik_iteration(w, base.mit(phi=K._phi_c(w, c)))
        return float(L.absorption(w, sp.pi)[w.start]) < 0.5

    assert not steht(0.0) and steht(300.0)
    assert abs(-_bisektion(steht, 0.0, 300.0) - erwartet) < 0.02


def test_regel_sagt_fuer_jeden_bonus_und_jede_strafe_im_band_nichts_aendern():
    """README: die Regel sagt für jeden Bonus bis 0,8 mal B* und jede Strafe von 50 bis 300 (wahre Kosten 100) „nichts ändern“. Das Band ist eine Voreinstellung der Regel,
    kein belegter Bereich: ob es genügt, sagt nur die Messung an ihren Werten."""
    for strafe in (50.0, 55.0, 100.0, 120.0, 220.0, 280.0, 300.0):
        assert RG.regel_v1(_spez(hazard=True, strafe=strafe, x_wahr=100.0), OBS_STEHT, None)[0] == "M0", strafe
    for strafe in (49.0, 301.0):
        assert RG.regel_v1(_spez(hazard=True, strafe=strafe, x_wahr=100.0), OBS_STEHT, None)[0] == "M6", strafe
    for bonus in (0.0, 0.5 * RG.B_STERN, 0.75 * RG.B_STERN, 0.79 * RG.B_STERN):
        assert RG.regel_v1(_spez(fortschritt=bonus), OBS_STEHT, None)[0] == "M0", bonus
    assert RG.regel_v1(_spez(fortschritt=0.81 * RG.B_STERN), OBS_STEHT, None)[0] == "M5"
