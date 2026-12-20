"""Die Mini-Instanz von Hand (Plan, Abschnitt „Mini-Instanz von Hand“): 8 × 8 ohne Regale, Start (7,0), Ziel (0,7), 14 Schritte, p = 0, γ = 0,99.
Alle Erwartungswerte stehen hier als Rechnung (nicht als abgeschriebene Ausgabe des Codes)."""
import pytest

import rwv_beispiel as BSP
import rwv_constants as C
import rwv_eingriffe as K
import rwv_loeser as L
import rwv_regel as RG
import rwv_welt as W

G = 0.99
N = 14
REIHE = sum(G ** k for k in range(N))                 # 1 + γ + … + γ^13 = 13,125419
V_DICHT = -REIHE + 10 * G ** (N - 1)                  # −Σ + 10·0,99^13 = −4,350208


def test_hilfsgroessen_von_hand(mini_leer):
    assert int(mini_leer.entfernung[mini_leer.start]) == N == 7 + 7
    assert REIHE == pytest.approx(13.125419, abs=1e-6)
    assert G ** 13 == pytest.approx(0.877521, abs=1e-6) and G ** 14 == pytest.approx(0.868746, abs=1e-6)
    assert V_DICHT == pytest.approx(-4.350208, abs=1e-6)
    assert L.politik_iteration(mini_leer, K.WAHR_DICHT).V[mini_leer.start] == pytest.approx(V_DICHT, abs=1e-9)


def test_a_lebensbonus_der_roboter_wartet(mini_leer):
    s = 0.2
    stehen = s / (1 - G)                              # 20,0
    gehen = s * REIHE + 10 * G ** 13                  # 0,2·13,125419 + 8,77521 = 11,4003
    assert stehen == pytest.approx(20.0) and gehen == pytest.approx(11.4003, abs=1e-4) and stehen > gehen
    bel = W.Belohnung(s, 10.0, gamma=G)
    assert L.politik_iteration(mini_leer, bel).V[mini_leer.start] == pytest.approx(20.0, abs=1e-9)
    obs = K.beobachte(mini_leer, bel)
    assert obs["pz"] == pytest.approx(0.0, abs=1e-9) and obs["rest"] == pytest.approx(1.0, abs=1e-9)
    spez = K.spez_von(bel, mini_leer, 0.0, K.WAHR_DICHT)
    assert RG.regel_v1(spez, obs, None) == ("M1", ["lebensbonus"])
    assert K.regret(mini_leer, K.WAHR_DICHT, bel) == pytest.approx(100 + V_DICHT, abs=1e-6)          # 95,6498: −4,350 gegen −100
    assert K.regret(mini_leer, K.WAHR_DICHT, bel.mit(schritt=-1.0)) == pytest.approx(0.0, abs=1e-9)


def test_b_potential_am_ziel_zu_tief(mini_leer):
    c = 130.0
    phi = K._phi_c(mini_leer, c)
    start = mini_leer.start
    stehen = -100.0 - phi[start]                      # −100 + 144 = 44,0
    gehen = V_DICHT - phi[start] + G ** N * phi[mini_leer.ziel]
    assert phi[start] == pytest.approx(-c - 14) and stehen == pytest.approx(44.0)
    assert gehen == pytest.approx(26.713, abs=1e-3) and stehen > gehen
    bel = K.WAHR_DICHT.mit(phi=phi)
    assert L.politik_iteration(mini_leer, bel).V[start] == pytest.approx(44.0, abs=1e-9)
    c_stern = (V_DICHT + 100.0) / G ** N              # Gleichheit
    assert c_stern == pytest.approx(110.10, abs=0.005) and -c_stern == pytest.approx(RG.G_STERN_DICHT, abs=0.005)
    spez = K.spez_von(bel, mini_leer, 0.0, K.WAHR_DICHT)
    assert RG.regel_v1(spez, K.beobachte(mini_leer, bel), None) == ("M3", ["phi_ziel"])
    E = K.Entwurf(bel, K.WAHR_DICHT, 0.0, spez)
    assert K.regret(mini_leer, K.WAHR_DICHT, K.eingriff("M3", E, mini_leer)[0]) == pytest.approx(0.0, abs=1e-9)
    assert K.regret(mini_leer, K.WAHR_DICHT, bel) == pytest.approx(100 + V_DICHT, abs=1e-6)


def test_c_strafe_zu_klein(mini_gefahr):
    w = mini_gefahr
    x_stern = (-V_DICHT - (1 + G)) / G                # −1,99 − 0,99 X = −4,350208  →  X* = 2,384049
    assert x_stern == pytest.approx(2.384049, abs=1e-6)
    wahr = K.WAHR_DICHT.mit(gefahr=100.0)
    klein = K.WAHR_DICHT.mit(gefahr=1.0)
    weg, ende, _ = K.pfad_des_entwurfs(w, klein)
    assert ende == "gefahr" and len(weg) - 1 == 2     # X = 1 < X*: der Weg endet in der Gefahr, Länge 2 (Wert −2,980)
    weg, ende, _ = K.pfad_des_entwurfs(w, wahr)
    assert ende == "ziel" and len(weg) - 1 == N       # X = 100: sicherer Weg
    assert -(1 + G) - G * 1.0 == pytest.approx(-2.980)
    spez = K.spez_von(klein, w, 0.0, wahr)
    assert RG.regel_v1(spez, K.beobachte(w, klein), None) == ("M6", ["strafe"])
    wert_gefahr_wahr = -(1 + G) - G * 100.0            # Weg über die Gefahr unter der wahren Strafe: −1,99 − 99 = −100,99
    assert wert_gefahr_wahr == pytest.approx(-100.99)
    assert K.regret(w, wahr, klein) == pytest.approx(V_DICHT - wert_gefahr_wahr, abs=1e-6)         # 96,6398
    assert K.regret(w, wahr, klein) == pytest.approx(96.6398, abs=1e-4)
    assert K.regret(w, wahr, wahr) == pytest.approx(0.0, abs=1e-9)


def test_d_zwei_fehler_zugleich():
    m = BSP.mini_instanz(0.2, 1.0, 0.0)
    r = m["regret"]
    assert m["ausgang"]["rest"] == pytest.approx(1.0, abs=1e-9)                    # der Roboter steht
    assert r["ohne Eingriff"] == pytest.approx(95.650, abs=5e-4)
    assert r["nur Schritt auf −1"] == pytest.approx(96.640, abs=5e-4)               # schlimmer: jetzt geht er in die Gefahr
    assert r["nur Strafe auf 100"] == pytest.approx(95.650, abs=5e-4)
    assert r["beide Eingriffe"] == pytest.approx(0.0, abs=1e-9)
    assert m["tol"] == pytest.approx(0.087, abs=5e-4)                              # 2 % von 4,350
    assert m["regel"] == "M1" and m["regel_b"] == "KEINE" and sorted(m["gruende"]) == ["lebensbonus", "strafe"]
    # kein einzelner Eingriff genügt, beide zusammen schon
    assert min(r["nur Schritt auf −1"], r["nur Strafe auf 100"]) > m["tol"] >= r["beide Eingriffe"]
    assert m["tol"] == pytest.approx(0.02 * abs(V_DICHT), abs=1e-9)


def test_mini_instanz_konstanten_passen_zur_handrechnung():
    assert (C.MINI_R, C.MINI_GEFAHR) == (8, (6, 1))


def test_texte_nennen_die_handzahlen():
    """Zahlen aus den Texten der App (rwv_texte): die Strafschwelle der Mini-Instanz und der Kontrollanteil."""
    import rwv_texte as T
    x_stern = (-V_DICHT - (1 + G)) / G
    assert f"{x_stern:.2f}".replace(".", ",") == "2,38"
    assert "über 2,38" in "".join(k["zahl"] for k in T.karten()[2])
    assert "46 % Kontrollen" in T.GRENZEN
