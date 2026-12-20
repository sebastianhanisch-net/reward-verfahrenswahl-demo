"""End-to-end-Test mit Streamlits AppTest: lädt app.py, klickt jeden Schnellstart-Button, fährt jeden Regler an Minimum und Maximum, wählt jedes Symptom
und prüft, dass kein Python-Fehler auftritt (insbesondere keine doppelten Element-Schlüssel und keine Slider mit gleichem Minimum und Maximum).
Dazu: jedes Symptom und jeder Schnellstart zeigt die erwartete Antwort der Regel, und alle Regler zugleich am Maximum bleiben unter zwei Minuten."""
import os
import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rwv_constants as C
from rwv_presets import SETTING_SPECS

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
REGLER = ("selectbox", "slider", "number_input", "radio")


def _frisch() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _text(at) -> str:
    teile = [m.value for m in at.markdown] + [c.value for c in at.caption] + [m.body for m in at.success] + [m.body for m in at.info] + [m.body for m in at.warning] + [m.body for m in at.error]
    return "\n".join(str(t) for t in teile)


def _setze(at, key, wert):
    for art in REGLER:
        try:
            w = getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
        w.set_value(wert)
        return
    raise AssertionError(key)


def _grenzen(at):
    """(key, Minimum, Maximum) jedes Reglers der Seitenleiste."""
    out = []
    for w in at.sidebar.slider:
        out.append((w.key, w.min, w.max))
    for w in at.sidebar.number_input:
        out.append((w.key, w.min, w.max))
    roh = {"bild_select": (0, len(C.BILD_OPTIONEN) - 1), "p_select": (C.P_WAHL[0], C.P_WAHL[-1]), "raster_select": (C.RASTER_WAHL[0], C.RASTER_WAHL[-1])}
    for w in at.sidebar.selectbox:          # w.options sind die angezeigten Texte; gesetzt wird der Rohwert
        assert len(w.options) == len({"bild_select": C.BILD_OPTIONEN, "p_select": C.P_WAHL, "raster_select": C.RASTER_WAHL}[w.key])
        out.append((w.key, *roh[w.key]))
    for w in at.sidebar.radio:
        assert len(w.options) == 2
        out.append((w.key, 0, 1))
    return out


def test_app_laedt_ohne_fehler():
    at = _frisch()
    assert at.title and "Belohnung" in at.title[0].value


def test_jeder_schnellstart_laeuft_durch():
    namen = [b.label for b in _frisch().sidebar.button if b.label in C.PRESETS]
    assert set(namen) == set(C.PRESETS)
    for name in namen:
        at = _frisch()
        [b for b in at.sidebar.button if b.label == name][0].click().run(timeout=TIMEOUT)
        assert not at.exception, (name, [str(e) for e in at.exception])


def test_jeder_button_klick_wirft_nicht():
    labels = [b.label for b in _frisch().sidebar.button]
    assert labels
    for i, label in enumerate(labels):
        at = _frisch()
        at.sidebar.button[i].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])
    haupt = [b.label for b in _frisch().button]
    for i, label in enumerate(haupt):
        at = _frisch()
        at.button[i].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_jeder_regler_an_minimum_und_maximum():
    gr = _grenzen(_frisch())
    assert {k for k, _, _ in gr} == set(SETTING_SPECS)
    for key, lo, hi in gr:
        for wert in (lo, hi):
            at = _frisch()
            _setze(at, key, wert)
            at.run(timeout=TIMEOUT)
            assert not at.exception, (key, wert, [str(e) for e in at.exception])


def test_jedes_symptom_laeuft_durch():
    for i in range(len(C.BILD_OPTIONEN)):
        at = _frisch()
        _setze(at, "bild_select", i)
        at.run(timeout=TIMEOUT)
        assert not at.exception, (i, [str(e) for e in at.exception])


def test_jedes_raster_und_jedes_p_laeuft_durch():
    for R in C.RASTER_WAHL:
        for pw in C.P_WAHL:
            at = _frisch()
            _setze(at, "raster_select", R)
            _setze(at, "p_select", pw)
            at.run(timeout=TIMEOUT)
            assert not at.exception, (R, pw, [str(e) for e in at.exception])


def test_alle_regler_zugleich_am_minimum_und_am_maximum():
    """Eckfall-Matrix: alle Minima, alle Maxima der Seitenleiste; das Maximum (Raster 11, p = 20 %, Gefahr, Potenzial, Grenze) unter zwei Minuten."""
    gr = _grenzen(_frisch())
    for kante in (1, 2):
        at = _frisch()
        t0 = time.time()
        for key, lo, hi in gr:
            if key == "seed_input":
                continue
            _setze(at, key, lo if kante == 1 else hi)
        at.run(timeout=TIMEOUT)
        dauer = time.time() - t0
        assert not at.exception, (kante, [str(e) for e in at.exception])
        assert dauer < 120, (kante, dauer)


def test_kein_regler_hat_gleiches_minimum_und_maximum():
    for key, lo, hi in _grenzen(_frisch()):
        assert lo != hi, key


# ---------------------------------------------------------------------------------------------------------------------------------- Antworten der Regel in der Seite
ERWARTET = {
    "Der Roboter wartet": "Schritt auf −1",
    "Der Roboter kommt nicht an": "Bonus als Potenzial",
    "Der Roboter fährt in die Gefahr": "Strafe := wahre Kosten",
    "Der Roboter wartet vor der Gefahr": "Strafe := wahre Kosten",
    "Der Roboter lernt zu langsam": "Schritt auf −1",
    "Ich verlange eine Grenze": "Grenze statt Strafe",
}


@pytest.mark.parametrize("name", list(ERWARTET))
def test_schnellstart_nennt_den_erwarteten_eingriff(name):
    at = _frisch()
    [b for b in at.sidebar.button if b.label == name][0].click().run(timeout=TIMEOUT)
    assert not at.exception
    assert ERWARTET[name] in _text(at), name


def test_zwei_fehler_zugleich_nennt_den_vorrang_eingriff_und_sagt_dass_er_nicht_genuegt():
    at = _frisch()
    [b for b in at.sidebar.button if b.label == "Zwei Fehler zugleich"][0].click().run(timeout=TIMEOUT)
    assert not at.exception
    t = _text(at)
    assert "Schritt auf −1" in t and "genügt" in t


def test_aktives_preset_ist_primary():
    at = _frisch()
    typen = {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}
    assert list(typen.values()).count("primary") == 1
