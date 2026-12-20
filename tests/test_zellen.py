"""Die gespeicherte Messung: Aufbau der Zellenlisten, Gleichheit mit der Tabelle, und Stichproben, die mit den Funktionen der Demo neu gerechnet werden.

Die Tabelle (`daten/`) ist die Messung der Prüfmengen; hier wird nachgerechnet, dass die Funktionen dieser Demo sie erzeugen: Regret, Beobachtung, Regel-Antworten
bis auf Rundung (9 Stellen). Zählungen gelten exakt."""
import json

import pytest

import rwv_constants as C
import rwv_eingriffe as K
import rwv_lernzeit as LZ
import rwv_regel as RG
import rwv_sieger as SG
import rwv_zellen as Z


def _t(v):
    """Varianten kommen aus JSON als Listen zurück: wieder Tupel."""
    return tuple(_t(x) for x in v) if isinstance(v, list) else v


@pytest.fixture(scope="module")
def tabelle():
    return json.load(open(C.DATEI_EXAKT, encoding="utf-8"))


@pytest.fixture(scope="module")
def lern():
    return json.load(open(C.DATEI_LERN, encoding="utf-8"))["gruppen"]


def test_zellenlisten_haben_die_gemessene_groesse():
    assert len(Z.exakt_zellen(1)) == 1404 and len(Z.exakt_zellen(2)) == 1584
    assert len(Z.MENGE1["exakt"]) == 39 and len(Z.MENGE2["exakt"]) == 44
    assert len(Z.lern_zellen(1)) == 45 and len(Z.lern_zellen(2)) == 30
    assert sum(1 for f, _ in Z.MENGE2["exakt"] if f in Z.KOMB) == 18 and sum(1 for f, _ in Z.MENGE1["exakt"] if f in Z.KOMB) == 8
    seeds1 = {z[3] for z in Z.exakt_zellen(1)}
    seeds2 = {z[3] for z in Z.exakt_zellen(2)}
    assert min(seeds1) >= 70000 and max(seeds1) < 80000 and min(seeds2) >= 90000 and max(seeds2) < 100000 and not seeds1 & seeds2


def test_die_pruefmengen_teilen_keine_variante():
    """Prüfmenge 2 hat nur Zahlenwerte, die in Prüfmenge 1 nicht vorkommen (je Familie und Wert)."""
    v1 = {(f, str(v)) for f, v in Z.MENGE1["exakt"] + Z.MENGE1["lern"]}
    v2 = {(f, str(v)) for f, v in Z.MENGE2["exakt"] + Z.MENGE2["lern"]}
    assert not v1 & v2


def test_tabelle_enthaelt_genau_die_zellen_der_listen(tabelle):
    for m in (1, 2):
        ids = [Z.zell_id(z["fam"], z["var"], z["R"], z["seed"], z["p"]) for z in tabelle["mengen"][str(m)]]
        soll = [Z.zell_id(*z) for z in Z.exakt_zellen(m)]
        assert ids == soll


def test_lerntabelle_enthaelt_genau_die_gruppen(lern):
    assert len(lern) == 75
    for g in lern:
        fam, var, R, p, seeds, seed_lern = Z.lern_zellen(g["menge"])[g["nr"]]
        assert (g["fam"], _t(g["var"]), g["R"], g["p"], g["seed_lern"]) == (fam, var, R, p, seed_lern)


@pytest.mark.parametrize("menge", [1, 2])
def test_stichprobe_exakter_zellen_rechnet_gleich_nach(tabelle, menge):
    zs = tabelle["mengen"][str(menge)]
    for i in range(0, len(zs), 36):                                # 40 Zellen je Prüfmenge, quer durch alle Familien
        z = zs[i]
        var = _t(z["var"])
        r = K.exakte_zelle(z["fam"], var, z["R"], z["seed"], z["p"])
        assert set(r["rep"]) == set(z["rep"]), z
        for n, v in r["rep"].items():
            assert v == pytest.approx(z["rep"][n], abs=1e-7), (z["fam"], var, n)
        for n, v in r["mass"].items():
            assert v == pytest.approx(z["mass"][n], abs=1e-7)
        assert r["vstar"] == pytest.approx(z["vs"], abs=1e-7)
        assert r["obs"]["rest"] == pytest.approx(z["obs"]["rest"], abs=1e-7)
        assert RG.regel_v1(r["spez"], r["obs"], None)[0] == z["v1"]
        assert RG.regel_b(r["spez"], r["obs"], None)[0] == z["b"]
        assert SG.sieger_exakt(r) == SG.sieger_exakt(z)


def test_obs_und_rest_horizont_der_tabelle_sind_ein_wahrscheinlichkeitsvektor(tabelle):
    for m in ("1", "2"):
        for z in tabelle["mengen"][m]:
            o = z["obs"]
            assert o["pz"] >= -1e-9 and o["pg"] >= -1e-9 and o["rest"] >= 0.0
            assert o["pz"] + o["pg"] + o["rest"] == pytest.approx(1.0, abs=1e-6)
            assert z["rest"]["13"] == pytest.approx(o["rest"], abs=1e-9)
            assert z["rest"]["40"] <= z["rest"]["13"] + 1e-9           # mit längerem Horizont endet nie weniger


def test_regret_ist_nie_negativ_ausser_rundung(tabelle):
    kleinster = min(r for m in ("1", "2") for z in tabelle["mengen"][m] for r in z["rep"].values())
    assert kleinster > -1e-6


@pytest.mark.parametrize("menge,nr", [(1, 0), (2, 0)])
def test_stichprobe_lerngruppe_rechnet_gleich_nach(lern, menge, nr):
    """Eine Lerngruppe je Prüfmenge neu gelernt (nur ohne Eingriff und mit Schrittabzug): gleiche Mediane, gleiche Abbrüche (SplitMix64, bitgleich)."""
    g = next(x for x in lern if x["menge"] == menge and x["nr"] == nr)
    fam, var, R, p, seeds, seed_lern = Z.lern_zellen(menge)[nr]
    neu = LZ.lern_gruppe(fam, var, R, list(seeds), p, seed_lern=seed_lern, namen=("M0", "M1"))
    assert "M0" in neu["rep"] and set(neu["rep"]) <= set(g["rep"])
    for n in neu["rep"]:
        assert neu["rep"][n]["median"] == g["rep"][n]["median"]
        assert neu["rep"][n]["abbrueche"] == g["rep"][n]["abbrueche"]
        assert neu["rep"][n]["regret"] == pytest.approx(g["rep"][n]["regret"], abs=1e-7)
