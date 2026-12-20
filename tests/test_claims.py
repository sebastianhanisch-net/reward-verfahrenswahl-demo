"""Jede Zahl der README (Abschnitte „Wie verlässlich? Die Messung“ und „Zwei Fehler zugleich“) wird aus der gespeicherten Messung mit denselben Funktionen gerechnet,
die die App benutzt (`rwv_evaluation`, `rwv_auswertung`), in die Schreibweise der README gebracht und dort gesucht.

Zählungen gelten exakt; Prozentzahlen auf eine Stelle (Dezimalkomma). Steht eine Zahl nicht in der README, ist die README veraltet (oder die Messung geändert)."""
import re
from pathlib import Path

import pytest

import rwv_auswertung as A
import rwv_evaluation as EV
import rwv_regel as RG
import rwv_texte as T

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def pc(k, n):
    return f"{100.0 * k / n:.1f}".replace(".", ",")


def von(k, n):
    return f"{k} von {n}"


def hat(s):
    assert s in README, s


@pytest.fixture(scope="module")
def kern():
    return EV.kern()


def test_kopfzahl_beider_mengen(kern):
    b = kern["beide"]
    assert (b["k"], b["n"]) == (2072, 2127)
    hat(von(b["k"], b["n"]))
    hat(pc(b["k"], b["n"]) + " %")
    lo, hi = b["ci"][0]
    hat(f"95-%-Bereich je Variante {pc(lo * 1000, 1000)} bis {pc(hi * 1000, 1000)} %")
    z = b["zaehl"]
    for v in ("Regel B", "immer D0", "immer S0", "immer M0"):
        hat(f"{z[v]} von {b['n']} | {pc(z[v], b['n'])} %")
    for m, (k_, n_) in ((1, (1128, 1161)), (2, (944, 966))):
        d = kern[f"m{m}"]
        assert (d["k"], d["n"]) == (k_, n_)
        hat(f"{von(d['k'], d['n'])} ({pc(d['k'], d['n'])} %, Bereich {pc(d['ci'][0][0] * 1000, 1000)} bis {pc(d['ci'][0][1] * 1000, 1000)} %)")
    assert b["k"] == kern["m1"]["k"] + kern["m2"]["k"] and b["n"] == kern["m1"]["n"] + kern["m2"]["n"]


def test_zellmischung_und_bloecke(kern):
    ex = kern["exakt"]
    assert ex["n"] == 2052 and ex["kontrollen"] == 936 and ex["defekt_n"] == 1116
    hat(f"{ex['kontrollen']} von {ex['n']} exakten Zellen ({pc(ex['kontrollen'], ex['n'])} %)")
    hat(f"**{ex['defekt']['Regel v1']}** ({pc(ex['defekt']['Regel v1'], ex['defekt_n'])} %)")
    hat(f"{ex['defekt']['immer D0']} ({pc(ex['defekt']['immer D0'], ex['defekt_n'])} %)")
    hat(f"{ex['defekt']['immer S0']} ({pc(ex['defekt']['immer S0'], ex['defekt_n'])} %)")
    hat(f"{ex['defekt']['immer M0']} ({pc(ex['defekt']['immer M0'], ex['defekt_n'])} %)")
    hat(f"{ex['kontrolle']['Regel v1']} ({pc(ex['kontrolle']['Regel v1'], ex['kontrollen'])} %)")
    hat(f"{ex['kontrolle']['immer D0']} ({pc(ex['kontrolle']['immer D0'], ex['kontrollen'])} %)")
    assert ex["kontrolle"]["immer D0"] > ex["kontrolle"]["Regel v1"]        # die Daumenregel schlägt die Regel in den Kontrollen
    assert ex["defekt"]["Regel v1"] > ex["defekt"]["immer D0"]


def test_je_p(kern):
    p = kern["p"]
    hat(f"p = 0: {p[0.0]['Regel v1']} von {p[0.0]['n']}")
    hat(f"p = 0,1: {p[0.1]['Regel v1']} von {p[0.1]['n']} ({pc(p[0.1]['Regel v1'], p[0.1]['n'])} %)")
    hat(f"p = 0,2: {p[0.2]['Regel v1']} von {p[0.2]['n']} ({pc(p[0.2]['Regel v1'], p[0.2]['n'])} %)")


def test_fehlerzonen(kern):
    zo = kern["zonen"]
    hat(f"in {zo['bonus'][0]} von {zo['bonus'][1]} Zellen mit Rutschen")
    hat(f"in {zo['strafe'][0]} von {zo['strafe'][1]} Zellen mit Rutschen")
    assert kern["zonen"]["bonus"][0] > 0 and zo["strafe"][0] > 0
    hat(f"B* = {T.z3(RG.B_STERN)}")


def test_strafband_bei_p02():
    """README: bei p = 0,2 treffen Strafe 100 und 120 in allen Zellen, 60, 80, 150, 200 und 250 nicht in allen."""
    ex, _ = A.lade()
    for var, alle in ((100, True), (120, True), (60, False), (80, False), (150, False), (200, False)):
        zs = [c for c in ex if c["fam"] in ("E", "C") and c["var"] == var and c["p"] == 0.2]
        assert zs, var
        assert all(A.treffer(c, c["v1"]) for c in zs) == alle, var
    zs = [c for c in ex if c["fam"] == "C" and c["var"] == 250 and c["p"] == 0.2]
    assert not all(A.treffer(c, c["v1"]) for c in zs)


def test_toleranz(kern):
    t = kern["tol"]
    (k1, n1), (k2, n2) = t[(0.005, 0.02)]
    assert pc(k1, n1) == pc(k2, n2)                                    # die README nennt eine Zahl für beide Prüfmengen
    hat(f"{pc(k1, n1)} % (Prüfmenge 1: {von(k1, n1)}, Prüfmenge 2: {von(k2, n2)})")
    (g1, m1), (g2, m2) = t[(0.1, 0.2)]
    hat(f"{pc(g1, m1)} % und {pc(g2, m2)} % ({von(g1, m1)}, {von(g2, m2)})")
    assert (n1, n2) == (1116, 936) == (m1, m2)


def test_lernzeit(kern):
    ln = kern["lern"]
    k, n = ln["alle"]
    assert n == 75 == kern["lern_n"]
    hat(f"trifft die Regel {k} ({pc(k, n)} %)")
    hat(f"Prüfmenge 1 {ln[1][0]} von {ln[1][1]}, Prüfmenge 2 {ln[2][0]} von {ln[2][1]}")
    sp = kern["lern_massspanne"]
    a, b, c = (sp[m][0][0] for m in ((1.25, 5.0), (2.0, 15.0), (1.5, 10.0)))
    hat(f"mit „höchstens das 1,25-Fache plus 5 Episoden“ {a} von 75")
    hat(f"„2-Fache plus 15“ {b} von 75")
    hat(f"({pc(a, 75)} bis {pc(b, 75)} %)")
    assert c == k


def test_horizont(kern):
    h = kern["horizont"]
    n = kern["horizont_n"]
    hat(f"in {h['20']}, {h['30']} und {h['40']} von {n} Zellen")


def test_kombination(kern):
    s = kern["komb"][None]
    hat(f"{s['v1']} ({pc(s['v1'], s['n'])} %)")
    hat(f"träfe {s['keine']} ({pc(s['keine'], s['n'])} %)")
    hat(f"weil in {s['leer']} Zellen kein einzelner Eingriff genügt")
    hat(f"In allen {s['leer']} Zellen")
    assert s["paar_leer"] == s["paar_ok"] == s["leer"]
    k0, k1, k2 = (kern["komb"][p] for p in (0.0, 0.1, 0.2))
    hat(f"Bei p = 0 ist die Regel besser ({k0['v1']} gegen {k0['keine']} von {k0['n']} Zellen)")
    hat(f"bei p = 0,1 ({k1['v1']} gegen {k1['keine']}) und p = 0,2 ({k2['v1']} gegen {k2['keine']})")
    assert k1["v1"] < k1["keine"] and k2["v1"] < k2["keine"] and k0["v1"] > k0["keine"]
    assert s["n"] == 936


def test_k4k_von_hand_und_labyrinth():
    d = EV.k4k()
    hat(f"in {d['m1_genuegt']} von {d['n']} Zellen ({d['m1_genuegt_p'][0.0]}, {d['m1_genuegt_p'][0.1]} und {d['m1_genuegt_p'][0.2]} bei p = 0, 0,1 und 0,2)")
    hat(f"in {d['leer']} von {d['n']} genügt kein einzelner Eingriff")
    hat(f"in allen {d['klasse_paar_ok']} Zellen der Klasse her, in denen kein Einzeleingriff genügt")
    assert d["klasse_paar_ok"] == d["klasse_leer"]


def test_schwellen_der_symptomkarte():
    hat(f"größer als {T.z3(RG.S_STERN)}")
    hat(f"Bonus ab {T.z3(RG.B_STERN)}")
    hat(f"ab {T.z3(RG.BONUS_ANTEIL * RG.B_STERN)}")
    hat(f"unter −{T.z2(abs(RG.G_STERN_DICHT))}")
    hat(f"unter −{T.z2(abs(RG.G_STERN_SP))}")
    assert abs(RG.G_STERN_DICHT + 110.10) < 0.005 and abs(RG.G_STERN_SP + 10.10) < 0.005


def test_readme_hat_footer_als_letzten_absatz():
    footer = "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
    assert README.rstrip().endswith(footer)
    assert re.search(r"\*\*Live:\*\* https://sebastianhanisch-reward-verfahrenswahl-demo\.streamlit\.app/ ", README)
    assert "github.com/sebastianhanisch-net/reward-verfahrenswahl-demo" in README


def test_links_auf_die_stuecke_stehen_in_der_readme_und_folgen_dem_schema():
    for nr, (ordner, titel) in T.STUECKE.items():
        adresse = f"https://sebastianhanisch-{ordner}.streamlit.app/"
        assert T.stueck_adresse(nr) == adresse
        assert adresse in README, ordner
        assert T.stueck(nr) == f"[{titel}]({adresse})"
    assert len(T.STUECKE) == 7


# ---------------------------------------------------------------------------------------------------------------------------------- Befunde der Aussagenprüfung (AUSSAGEN-08)
def test_kontrolle_und_defekt_sind_marken_der_konstruktion_der_ausgang_getrennt(kern):
    au, ex = kern["ausgang"], kern["exakt"]
    assert (au["m0_genuegt"], au["noetig"]) == (1077, 975) and au["m0_genuegt"] + au["noetig"] == ex["n"]
    assert au["m0_genuegt"] == ex["zaehl"]["immer M0"]
    assert au["kontrolle_noetig"] == ex["kontrollen"] - ex["kontrolle"]["immer M0"] == 41
    assert au["defekt_m0"] == ex["defekt"]["immer M0"] == 182
    assert (au["noetig_regel"], au["noetig"]) == (924, 975) and au["noetig_kontrolle_regel"] == 0       # alle 41 „Kontrollen“ mit nötigem Eingriff sind Fehlgriffe
    hat(f"in 895 von 936; die übrigen {au['kontrolle_noetig']} sind Zellen")
    hat(f"in {au['defekt_m0']} der {ex['defekt_n']} Zellen mit Defekt")
    hat(f"({au['noetig']} Zellen), trifft die Regel {au['noetig_regel']} von {au['noetig']} ({pc(au['noetig_regel'], au['noetig'])} %)")
    hat(f"die {au['kontrolle_noetig']} Kontrollen mit nötigem Eingriff sind darunter alle Fehlgriffe")


def test_die_41_kontrollen_mit_noetigem_eingriff_sind_bonus_und_strafe_bei_rutschen():
    ex, _ = A.lade()
    zs = [c for c in A.ohne_kombination(ex) if c["block"] == "Kontrolle" and "M0" not in c["S"]]
    assert len(zs) == 41
    assert {c["fam"] for c in zs} == {"B", "E"} and all(c["p"] > 0 for c in zs)
    assert {c["var"] for c in zs if c["fam"] == "B"} == {0.6, 0.7} and {c["var"] for c in zs if c["fam"] == "E"} == {60, 80, 150, 200}
    hat("Bonus 0,6 und 0,7 mal B* und mit Strafen von 60 bis 200, alle bei Rutschen")


def test_zwei_bausteine_was_genuegt(kern):
    ka = kern["komb_ausgang"]
    assert (ka["n"], ka["leer"], ka["einzel"], ka["m0"]) == (936, 535, 360, 41) and ka["leer"] + ka["einzel"] + ka["m0"] == ka["n"]
    hat(f"in {ka['leer']} kein einzelner Eingriff, in {ka['einzel']} ein einzelner, in {ka['m0']} „nichts ändern“")
    ex, _ = A.lade()
    m0 = [c for c in ex if c["block"] == "Kombination" and "M0" in c["S"]]
    assert {(c["fam"], c["var"]) for c in m0} == {("K2", (900, 0.9)), ("K5", (0.9, 8))}        # Bonus 0,9 mal B* und Strafe 8 und 900: bei p = 0 harmlos
    assert all(c["v1"] == "KEINE" for c in m0)                                                  # die Regel sagt dort „keine Einzelempfehlung“: Fehlgriff
    hat("Bonus 0,9 mal B* (unter der Schwelle) und Strafen 8 und 900")


def test_passende_paare_je_klasse(kern):
    pa = kern["paare"]
    assert pa[("K2", "M6+M5w")] == (49, 49) and pa[("K2", "M6+M5")] == (41, 49)
    hat("(in allen 49 Zellen), mit „Bonus als Potenzial“ trifft das Paar in 41 von 49")
    for (fam, name), (ok, n) in pa.items():
        if (fam, name) != ("K2", "M6+M5"):
            assert ok == n, (fam, name, ok, n)                   # jedes andere Paar der Klassen trägt in allen Zellen ohne Einzeleingriff
    assert sum(1 for k in pa if k[0] == "K2") == 2


def test_ueberschneidung_der_pruefmengen_mit_dem_entwurf(kern):
    u1, u2 = kern["ueberschneidung"][1], kern["ueberschneidung"][2]
    assert (u1["exakt_gleich"], u1["exakt_n"], u1["lern_gleich"], u1["lern_n"]) == (252, 1404, 36, 45) and u1["raster"] == [] and u1["lern_raster"] == []
    assert (u2["exakt_gleich"], u2["lern_gleich"]) == (0, 0) and u2["raster"] == [8, 10] and u2["lern_raster"] == [10]
    hat(f"In Prüfmenge 1 haben {u1['exakt_gleich']} von {u1['exakt_n']} exakten Zellen und {u1['lern_gleich']} von {u1['lern_n']} Lerngruppen dieselben Werte")
    hat("in Prüfmenge 2 ist kein Wert gleich, aber die Raster 8 und 10 (Lernzeit: 10) kamen im Entwurf schon vor")
    assert pc(u1["exakt_gleich"], u1["exakt_n"]).startswith("17,9")                             # „18 %“ des Prüfers


def test_toleranz_auch_bei_zwei_bausteinen(kern):
    nt = kern["nahe_toleranz"]
    assert (nt["zellen"], nt["n"]) == (8, 1584)
    hat(f"in {nt['zellen']} von {nt['n']} Zellen der Regret mindestens eines Eingriffs höchstens 1 % der Toleranz")


def test_lernquote_ist_ein_stichprobenwert(kern):
    ls = EV.lernseed()
    assert ls and ls["gruppen"] == 4 and ls["seeds"] == [13, 17]
    assert kern["lern"]["alle"] == (71, 75) and sum(len(v) for v in ls["je_gruppe"].values()) == 8
    a, b = (ls["treffer_je_seed"][s] for s in (13, 17))
    assert (a, b) == (3, 3) and kern["lern"]["alle"][0] + a == 74 == kern["lern"]["alle"][0] + b
    hat("bei 74 statt 71 von 75")
    hat(f"Seeds 13 und 17 neu gelernt (`tools/rwv_tabellen.py lernseed`): mit Lern-Seed 13 traf die Regel in {a} dieser 4 Gruppen (gespeichert: 0), mit Lern-Seed 17 in {b}; "
        f"in {ls['nie_treffer']} Gruppen nie, in {ls['immer_treffer']} in beiden Läufen")


def test_keine_veralteten_formulierungen_in_readme_und_app():
    app = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    for alt in ("Kontrollen ohne Defekt", "lauter Zahlenwerten", "alle Zahlenwerte neu", "Labyrinth-Seeds", "neuen Werten", "nicht für die Regel benutzt", "Der Roboter nimmt den Umweg", "über einen Umweg, den"):
        assert alt not in README and alt not in app, alt
    assert "nach der Konstruktion" in README and "nach der Konstruktion" in app
