"""Das Live-Beispiel: Antwort der Regel zu jedem Schnellstart, Orakel gegen den Kern, Eigenschaften (ein Eingriff ändert nur einen Baustein, die wahre Belohnung hat Regret 0),
Randfälle (Strafe 0 und 2000, Potenzial an, Grenze, Raster 7 und 11, p = 0,2) und der Permalink der Schnellstarts."""
import numpy as np
import pytest

import rwv_beispiel as BSP
import rwv_constants as C
import rwv_eingriffe as K
import rwv_presets as P
import rwv_welt as W


def _eingabe(preset):
    s = C.PRESETS[preset]
    return BSP.Eingabe(s["schritt"], s["bonus"], bool(s["gefahr"]), float(s["strafe"]), bool(s["phi"]), float(s["phizi"]), bool(s["grenze"])), s


def _lauf(preset):
    e, s = _eingabe(preset)
    lern = float(s["lern"]) if s["lern"] > 0 else None
    return BSP.pruefe(e, s["raster"], s["seed"], s["p"] / 100.0, lern)


# ---------------------------------------------------------------------------------------------------------------------------------- Schnellstarts
@pytest.mark.parametrize("name,regel", [
    ("Der Roboter wartet", "M1"), ("Der Roboter kommt nicht an", "M5"), ("Der Roboter fährt in die Gefahr", "M6"), ("Der Roboter wartet vor der Gefahr", "M6"),
    ("Zwei Fehler zugleich", "M1"), ("Der Roboter lernt zu langsam", "M1"), ("Ich verlange eine Grenze", "M7")])
def test_schnellstart_antwort_der_regel(name, regel):
    assert _lauf(name)["regel"] == regel


@pytest.mark.parametrize("name", ["Der Roboter wartet", "Der Roboter kommt nicht an", "Der Roboter fährt in die Gefahr", "Der Roboter wartet vor der Gefahr"])
def test_einzelfehler_der_regel_stellt_die_wahre_rueckgabe_her(name):
    r = _lauf(name)
    assert r["regret_ohne"] > r["tol"]                       # ohne Eingriff ist der Entwurf nicht zulässig
    assert r["regel"] in r["sieger"]                         # der Eingriff der Regel stellt die wahre Rückgabe her
    assert r["regret_nach"] <= r["tol"]


def test_zwei_fehler_zugleich_der_vorrang_eingriff_genuegt_nicht():
    r = _lauf("Zwei Fehler zugleich")
    assert sorted(r["gruende"]) == ["lebensbonus", "strafe"]
    assert r["regret_ohne"] > r["tol"]
    assert r["regel"] == "M1" and "M1" not in r["sieger"]
    assert r["regel_b"] == "KEINE"


def test_umweg_fall_entspricht_der_messzelle():
    """Schnellstart „Umweg“: Familie C (Strafe 600), Raster 9, Seed 70900, p = 0,2: Regret ohne Eingriff 9,77 (Messung der Planung)."""
    r = _lauf("Der Roboter wartet vor der Gefahr")
    assert r["regret_ohne"] == pytest.approx(9.770762, abs=1e-5)
    assert r["vstar"] == pytest.approx(-30.991682, abs=1e-5)


def test_lernen_zu_langsam_ohne_messung_sagt_nichts_ueber_die_lernzeit():
    e, s = _eingabe("Der Roboter lernt zu langsam")
    ohne = BSP.pruefe(e, s["raster"], s["seed"], 0.0, None)
    assert ohne["regel"] == "M0" and ohne["gruende"] == []
    mit = BSP.pruefe(e, s["raster"], s["seed"], 0.0, 312.0)
    assert mit["regel"] == "M1" and mit["gruende"] == ["lernzeit"]
    assert BSP.pruefe(e, s["raster"], s["seed"], 0.0, 30.0)["regel"] == "M0"        # genau 30: nicht über der Schwelle (Regel: größer als 30)
    assert BSP.pruefe(e, s["raster"], s["seed"], 0.0, 31.0)["regel"] == "M1"


def test_grenze_gibt_m7_und_rechnet_keinen_eingriff():
    r = _lauf("Ich verlange eine Grenze")
    assert r["regel"] == "M7" and r["namen"] == [] and r["nach"] is None


def test_presets_sind_gueltige_einstellungen():
    for name, s in C.PRESETS.items():
        for key, spec in P.SETTING_SPECS.items():
            wert = s.get(spec.url_param, spec.default)
            assert spec.lo <= wert <= spec.hi, (name, key, wert)
        assert s["p"] in C.P_WAHL and s["raster"] in C.RASTER_WAHL
        assert name in C.PRESET_HELP


# ---------------------------------------------------------------------------------------------------------------------------------- Orakel und Eigenschaften
def test_orakel_live_gleich_kern_rechnung():
    """Das Live-Beispiel rechnet über dieselben Kernfunktionen wie die Messung: gleiche Zahlen wie eine Messzelle (Familie A, Schritt 0,4, Raster 9, Seed 70900)."""
    e = BSP.Eingabe(0.4)
    z = K.exakte_zelle("A", 0.4, 9, 70900, 0.0)
    r = BSP.pruefe(e, 9, 70900, 0.0)
    assert r["vstar"] == pytest.approx(z["vstar"], abs=1e-12)
    assert r["tol"] == pytest.approx(z["tol"], abs=1e-12)
    assert r["rep"]["M0"] == pytest.approx(z["rep"]["M0"], abs=1e-9) and r["rep"]["M1"] == pytest.approx(z["rep"]["M1"], abs=1e-9)
    assert r["vstar"] == pytest.approx(-6.253639, abs=1e-6)


def test_wahre_belohnung_hat_regret_null_und_regel_sagt_nichts_aendern():
    for p in (0.0, 0.1, 0.2):
        for gefahr in (False, True):
            r = BSP.pruefe(BSP.Eingabe(-1.0, 0.0, gefahr, 100.0), 9, 70900, p)
            assert r["regel"] == "M0" and r["gruende"] == []
            assert abs(r["regret_ohne"]) < 1e-8, (p, gefahr)
            assert r["sieger"] and "M0" in r["sieger"]


def test_eingriff_aendert_nur_den_eigenen_baustein():
    w, E = BSP.baue_live(BSP.Eingabe(0.4, 1.0, True, 3.0, True, -50.0), 9, 70900, 0.1)
    b0 = E.bel
    b1 = K.eingriff("M1", E, w)[0]
    assert b1.schritt == -1.0 and b1.fortschritt == b0.fortschritt and b1.gefahr == b0.gefahr and np.array_equal(b1.phi, b0.phi)
    b6 = K.eingriff("M6", E, w)[0]
    assert b6.gefahr == K.X_W and b6.schritt == b0.schritt and b6.fortschritt == b0.fortschritt and np.array_equal(b6.phi, b0.phi)
    b5 = K.eingriff("M5w", E, w)[0]
    assert b5.fortschritt == 0.0 and b5.schritt == b0.schritt and b5.gefahr == b0.gefahr
    b3 = K.eingriff("M3", E, w)[0]
    assert b3.phi[w.ziel] == 0.0 and b3.schritt == b0.schritt and b3.gefahr == b0.gefahr


def test_regret_ist_nie_negativ():
    for e in (BSP.Eingabe(0.4), BSP.Eingabe(-1.0, 2.9), BSP.Eingabe(-1.0, 0.0, True, 3.0), BSP.Eingabe(-1.0, 0.0, True, 600.0), BSP.Eingabe(-1.0, 0.0, False, 100.0, True, -130.0)):
        for p in (0.0, 0.2):
            r = BSP.pruefe(e, 9, 70900, p)
            assert r["regret_ohne"] > -1e-8 and all(v > -1e-8 for v in r["rep"].values()), (e, p)


def test_die_regel_nennt_bei_zwei_verletzungen_keine_einzelempfehlung_ohne_vorrang():
    r = BSP.pruefe(BSP.Eingabe(-1.0, 2.9, True, 3.0), 9, 70900, 0.0)             # Bonus und zu kleine Strafe: der Bonus hat Vorrang, wenn der Roboter kreist
    assert sorted(r["gruende"]) == ["bonus", "strafe"]
    assert r["regel"] in ("M5", "KEINE")
    if r["regel"] == "KEINE":
        assert r["namen"] == ["M5", "M6"]


# ---------------------------------------------------------------------------------------------------------------------------------- Randfälle
@pytest.mark.parametrize("R", [7, 11])
@pytest.mark.parametrize("p", [0.0, 0.2])
def test_randraster_und_rutschen(R, p):
    r = BSP.pruefe(BSP.Eingabe(0.4), R, 70900, p)
    assert r["regel"] == "M1" and np.isfinite(r["regret_ohne"])
    assert 0.0 <= r["vorher"]["pz"] <= 1.0 + 1e-9 and r["vorher"]["pz"] + r["vorher"]["pg"] + r["vorher"]["rest"] == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize("strafe", [0.0, 2000.0])
def test_strafe_an_den_grenzen(strafe):
    r = BSP.pruefe(BSP.Eingabe(-1.0, 0.0, True, strafe), 9, 70900, 0.1)
    assert r["regel"] == "M6" and r["regret_ohne"] > -1e-8
    assert r["nach"] is not None and r["regret_nach"] <= r["tol"]


def test_strafe_ohne_gefahrzellen_aendert_nichts():
    a = BSP.pruefe(BSP.Eingabe(-1.0, 0.0, False, 0.0), 9, 70900, 0.0)
    assert a["regel"] == "M0" and abs(a["regret_ohne"]) < 1e-8


def test_potenzial_an_phi_ziel_null_ist_harmlos():
    r = BSP.pruefe(BSP.Eingabe(-1.0, 0.0, False, 100.0, True, 0.0), 9, 70900, 0.0)
    assert r["regel"] == "M0" and r["regret_ohne"] <= r["tol"]


def test_potenzial_am_ziel_zu_tief_wird_von_m3_behoben():
    r = BSP.pruefe(BSP.Eingabe(-1.0, 0.0, False, 100.0, True, -250.0), 9, 70900, 0.0)
    assert r["regel"] == "M3" and r["regret_ohne"] > r["tol"] and r["regret_nach"] <= r["tol"]


def test_mini_instanz_ist_deterministisch():
    a, b = BSP.mini_instanz(0.2, 1.0, 0.0), BSP.mini_instanz(0.2, 1.0, 0.0)
    assert a["regret"] == b["regret"] and a["regel"] == b["regel"]


def test_welt_ist_wiederholbar_bitgleich():
    w1 = W.neue_welt(9, seed=70900, p=0.1, gefahr_anteil=0.1)
    w2 = W.neue_welt(9, seed=70900, p=0.1, gefahr_anteil=0.1)
    assert np.array_equal(w1.wand, w2.wand) and np.array_equal(w1.gefahr, w2.gefahr) and np.array_equal(w1.P, w2.P)


# ---------------------------------------------------------------------------------------------------------------------------------- Texte gegen das Beispiel (Formulierungsfehler)
def test_jeder_schnellstart_tut_im_beispiel_das_was_sein_text_sagt():
    """Name und Hilfetext eines Schnellstarts behaupten, was der Roboter tut; hier wird der geplante Weg im Beispiel nachgesehen (Ausgang ohne Rutschen)."""
    for name, s in C.PRESETS.items():
        r = _lauf(name)
        v = r["vorher"]
        hilfe = C.PRESET_HELP[name]
        if "Umweg" in name or "Umweg" in hilfe:
            assert v["ende"] == "ziel" and len(v["weg"]) - 1 > int(r["w"].entfernung[r["w"].start]), name           # ein Umweg ist ein längerer Weg ans Ziel
        if "wartet" in name or "wartet" in hilfe or "steht" in hilfe:
            assert v["ende"] == "kreis" and len(set(v["weg"])) <= 2, name                                            # wartet: bleibt am Start oder pendelt zwischen zwei Feldern
        if "fährt in die Gefahr" in name:
            assert v["ende"] == "gefahr", name
        if "kommt nicht an" in name:
            assert v["ende"] == "kreis", name


def test_schnellstart_wartet_vor_der_gefahr_kommt_nur_durch_rutschen_an():
    r = _lauf("Der Roboter wartet vor der Gefahr")
    assert r["vorher"]["ende"] == "kreis"                                     # ohne Rutschen käme er nie an
    assert r["vorher"]["pz"] > 0.9                                            # mit Rutschen kommt er irgendwann an (nach 8192 Schritten)
    assert r["regret_ohne"] > r["tol"] and r["regret_ohne"] == pytest.approx(9.770762, abs=1e-5)
    assert "rutscht" in C.PRESET_HELP["Der Roboter wartet vor der Gefahr"] and "Umweg" not in C.PRESET_HELP["Der Roboter wartet vor der Gefahr"]


def test_lern_schnellstart_sieger_im_live_bild_enthalten_m0_und_die_hilfe_sagt_es():
    r = _lauf("Der Roboter lernt zu langsam")
    assert "M0" in r["sieger"]                                                # der exakte Regret kennt keine Lernzeit
    assert "Live-Bild kennt die Lernzeit nicht" in C.PRESET_HELP["Der Roboter lernt zu langsam"]
