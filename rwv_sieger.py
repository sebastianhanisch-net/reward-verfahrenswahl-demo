"""Messreihe 18 (Stück 8): Auswertregel für die Sieger-Mengen (eingefroren zusammen mit der Regel; hier nur die Wahrheit, keine Regel).

Exakte Zelle:  Sieger = alle anwendbaren Eingriffe mit Regret <= tol (tol = max(0,05; 2 % von |V*_wahr|)). Leer: kein Einzeleingriff genügt.
Lernzeit-Gruppe: zulässig = Regret <= tol und Abbrüche <= 10 % der Läufe; beste = kleinster Median unter den Zulässigen; Sieger = zulässig und Median <= 1,5 mal beste + 10.
Grenz-Zelle:   Sieger = {M7} und {M6}, wenn die Strafe bei lambda* mal 0,8 / 1 / 1,2 die Grenze (5 %) und den Ertrag (0,5 %) hält.
Maßstäbe (D0, S0) werden mit demselben Maß an der Sieger-Menge gemessen (ihr eigener Regret / Median), sie gehören nie selbst zur Sieger-Menge."""
import json
import os

HIER = os.path.dirname(os.path.abspath(__file__))
ABBRUCH_ANTEIL = 0.10
LERN_FAKTOR, LERN_PLUS = 1.5, 10.0


def lade(pfad):
    return [json.loads(z) for z in open(pfad, encoding="utf-8") if z.strip()]


def sieger_exakt(z):
    return sorted(n for n, r in z["rep"].items() if r <= z["tol"])


def mass_ok_exakt(z):
    return {n: bool(r <= z["tol"]) for n, r in z["mass"].items()}


def _lern_ok(rec, tol):
    return rec["regret"] <= tol and rec["abbrueche"] <= ABBRUCH_ANTEIL * rec["n"]


def sieger_lern(g):
    ok = {n: r for n, r in g["rep"].items() if _lern_ok(r, g["tol"])}
    if not ok:
        return []
    beste = min(r["median"] for r in ok.values())
    return sorted(n for n, r in ok.items() if r["median"] <= LERN_FAKTOR * beste + LERN_PLUS)


def mass_ok_lern(g):
    ok = {n: r for n, r in g["rep"].items() if _lern_ok(r, g["tol"])}
    beste = min(r["median"] for r in ok.values()) if ok else float("inf")
    return {n: bool(_lern_ok(r, g["tol"]) and r["median"] <= LERN_FAKTOR * beste + LERN_PLUS) for n, r in g["mass"].items()}


def sieger_grenze(z):
    return ["M6", "M7"] if z.get("m6_ok") else ["M7"]
