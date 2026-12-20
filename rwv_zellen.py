"""Die beiden Prüfmengen des Wegweisers: welche Zellen gemessen werden (Familie, Variante, Raster, Labyrinth-Seed, Rutschen p).

Prüfmenge 1: Labyrinth-Seeds ab 70000, Raster 7 / 9 / 11 (Lernzeit 9 / 11 / 13), je Raster 4 Labyrinthe, p in {0; 0,1; 0,2}.
Prüfmenge 2: neue SplitMix-Basis, Seeds ab 90000, Raster 8 / 10 / 12 (Lernzeit 10 / 12), Parameterwerte, die in Prüfmenge 1 nicht vorkommen.
Seed einer Zelle = basis + 100 · R + j (j = 0 bis 3). Die Regel v1 wurde vor der Messung beider Mengen eingefroren (Prüfsumme in `rwv_constants.py`).
Die Listen sind die der Planung (`messreihe_18_stueck8_messen.py` und `messreihe_19_stueck8_pruef2_messen.py`); ob die Demo dieselben Zellen
und dieselben Zahlen liefert, prüft `tests/test_zellen.py` an Stichproben gegen die gespeicherte Tabelle."""

PS = (0.0, 0.1, 0.2)

MENGE1 = dict(
    name="Prüfmenge 1", basis=70000, raster=(7, 9, 11), seeds=4, lern_raster=(9, 11, 13), seed_lern=7,
    exakt=[("A", 0.15), ("A", 0.4), ("A", 1.0), ("A0", 0.05), ("A0", -0.5), ("A0", 0.0), ("B", 0.6), ("B", 1.3), ("B", 2.5), ("C", 250), ("C", 600), ("C", 2000),
           ("D", 0.5), ("D", 3), ("D", 12), ("E", 60), ("E", 100), ("E", 150), ("F", ("sp", 12)), ("F", ("sp", 20)), ("F", ("sp", 40)), ("F", ("di", 115)),
           ("F", ("di", 160)), ("F", ("di", 250)), ("F", ("sp", 5)), ("F", ("di", 60)), ("J1", 0.5), ("J1", 1.0), ("J1", 2.0), ("J2", 1.5), ("J2", 3.0),
           ("K1", (0.4, 2.5)), ("K1", (0.15, 1.3)), ("K2", (600, 2.5)), ("K2", (250, 1.3)), ("K3", (160, 3)), ("K3", (115, 12)), ("K4", (0.4, 600)),
           ("K4", (0.15, 250))],
    lern=[("G", 0.0), ("G", 10.0), ("H", "manh"), ("H", "skal"), ("H", "kl")])

MENGE2 = dict(
    name="Prüfmenge 2", basis=90000, raster=(8, 10, 12), seeds=4, lern_raster=(10, 12), seed_lern=11,
    exakt=[("A", 0.25), ("A", 0.7), ("A0", -0.2), ("A0", 0.08), ("B", 0.7), ("B", 1.1), ("B", 1.8), ("B", 4.0), ("C", 400), ("C", 900),
           ("D", 2), ("D", 8), ("D", 40), ("E", 80), ("E", 120), ("E", 200), ("F", ("sp", 8)), ("F", ("sp", 25)), ("F", ("sp", 60)),
           ("F", ("di", 90)), ("F", ("di", 125)), ("F", ("di", 180)), ("J1", 0.7), ("J1", 1.5), ("J2", 0.8), ("J2", 2.2),
           ("K1", (0.25, 1.8)), ("K1", (0.7, 0.9)), ("K2", (400, 1.8)), ("K2", (900, 0.9)), ("K3", (125, 8)), ("K3", (200, 40)),
           ("K4", (0.25, 400)), ("K4", (0.7, 900)), ("K4k", (0.2, 1.0)), ("K4k", (0.4, 8)), ("K5", (1.8, 2)), ("K5", (0.9, 8)),
           ("K6", (125, 1.8)), ("K6", (200, 0.9)), ("K7", (0.25, 125)), ("K7", (0.7, 200)), ("K8", (125, 400)), ("K8", (200, 900))],
    lern=[("G", 5.0), ("G", -3.0), ("H", "manh2"), ("H", "skal5"), ("H", "kl2")])

MENGEN = {1: MENGE1, 2: MENGE2}
KOMB = ("K1", "K2", "K3", "K4", "K4k", "K5", "K6", "K7", "K8")
KLASSE = {"K1": "Lebensbonus + Bonus", "K2": "Strafe zu hoch + Bonus", "K3": "Φ(Ziel) tief + Strafe zu klein", "K4": "Lebensbonus + Strafe zu hoch",
          "K4k": "Lebensbonus + Strafe zu klein", "K5": "Bonus + Strafe zu klein", "K6": "Φ(Ziel) tief + Bonus", "K7": "Lebensbonus + Φ(Ziel) tief",
          "K8": "Φ(Ziel) tief + Strafe zu hoch"}
# Welche Eingriffe behandeln je einen der beiden Defekte (das „passende Paar“ der Klasse)
PASSEND = {"K1": [("M1", "M5"), ("M1", "M5w")], "K2": [("M6", "M5"), ("M6", "M5w")], "K3": [("M3", "M6"), ("M3w", "M6")], "K8": [("M3", "M6"), ("M3w", "M6")],
           "K4": [("M1", "M6")], "K4k": [("M1", "M6")], "K5": [("M6", "M5"), ("M6", "M5w")],
           "K6": [("M3", "M5"), ("M3", "M5w"), ("M3w", "M5w")], "K7": [("M1", "M3"), ("M1", "M3w")]}


def exakt_zellen(menge: int):
    """Alle exakten Zellen der Prüfmenge als Liste (Familie, Variante, Raster, Labyrinth-Seed, p), in fester Reihenfolge."""
    cfg = MENGEN[menge]
    out = []
    for fam, var in cfg["exakt"]:
        for R in cfg["raster"]:
            for j in range(cfg["seeds"]):
                seed = cfg["basis"] + 100 * R + j
                for p in PS:
                    out.append((fam, var, R, seed, p))
    return out


def lern_zellen(menge: int):
    """Alle Lerngruppen der Prüfmenge: (Familie, Variante, Raster, p, 6 Labyrinth-Seeds, Lern-Seed)."""
    cfg = MENGEN[menge]
    out = []
    for fam, var in cfg["lern"]:
        for R in cfg["lern_raster"]:
            for p in PS:
                out.append((fam, var, R, p, tuple(cfg["basis"] + 100 * R + j for j in range(6)), cfg["seed_lern"]))
    return out


def zell_id(fam, var, R, seed, p) -> str:
    return f"{fam}|{tuple(var) if isinstance(var, list) else var}|{R}|{seed}|{p}"


def block_exakt(fam: str, var) -> str:
    """Defekt: der Entwurf hat genau einen Defekt; Kontrolle: kein Defekt (hier stimmt „nichts ändern“); Kombination: zwei Defekte."""
    if fam in KOMB:
        return "Kombination"
    if fam in ("A0", "E", "J1", "J2"):
        return "Kontrolle"
    if fam == "B":
        return "Kontrolle" if var < 1.0 else "Defekt"
    if fam == "F":
        return "Kontrolle" if var[1] <= (10.1 if var[0] == "sp" else 110.1) else "Defekt"
    return "Defekt"


def block_lern(fam: str, var, menge: int) -> str:
    """Lern-Defekt: Anfangswert 0 (G) oder zu tiefer Anfangswert, oder ein Potenzial, das das Lernen lähmt (H, −Manhattan); sonst Lern-Kontrolle."""
    if menge == 1:
        return "Lern-Defekt" if (fam, var) in (("G", 0.0), ("H", "manh")) else "Lern-Kontrolle"
    return "Lern-Defekt" if (fam, var) in (("G", 5.0), ("G", -3.0), ("H", "manh2")) else "Lern-Kontrolle"


# Die Entwurfsmenge (Messreihe 18, Entwurf): Zellen, an denen die Schwellen für Rest, Gefahr, Lernzeit und den Vorrang abgelesen wurden. Sie steht nicht in den Zahlen der Demo;
# hier nur ihre Konfiguration, damit gezählt werden kann, wie viel von den Prüfmengen schon im Entwurf vorkam (`ueberschneidung`).
ENTWURF = dict(
    name="Entwurfsmenge", basis=50000, raster=(6, 8, 10), seeds=3, lern_raster=(8, 10),
    exakt=[("A", 0.2), ("A", 0.5), ("A0", 0.05), ("A0", -0.5), ("B", 0.5), ("B", 1.5), ("B", 3.0), ("C", 300), ("C", 1000), ("D", 1), ("D", 5), ("E", 100),
           ("F", ("sp", 15)), ("F", ("sp", 30)), ("F", ("di", 130)), ("F", ("di", 200)), ("F", ("sp", 5)), ("F", ("di", 60)), ("J1", 1.0), ("J2", 3.0),
           ("K1", (0.3, 2.0)), ("K2", (500, 2.0)), ("K3", (130, 3)), ("K4", (0.3, 500))],
    lern=[("G", 0.0), ("G", 10.0), ("H", "manh"), ("H", "skal")])


def ueberschneidung(menge: int) -> dict:
    """Wie viel einer Prüfmenge schon im Entwurf vorkam: Varianten mit gleicher Familie und gleichem Wert (exakte Zellen, Lerngruppen) und gemeinsame Raster.
    Rückgabe: exakt_gleich (Zellen), exakt_n, lern_gleich (Gruppen), lern_n, raster (gemeinsame Raster), lern_raster (gemeinsame Lern-Raster)."""
    cfg = MENGEN[menge]
    e_ex = {(f, str(v)) for f, v in ENTWURF["exakt"]}
    e_ln = {(f, str(v)) for f, v in ENTWURF["lern"]}
    ex = exakt_zellen(menge)
    ln = lern_zellen(menge)
    return dict(exakt_gleich=sum((z[0], str(z[1])) in e_ex for z in ex), exakt_n=len(ex),
                lern_gleich=sum((z[0], str(z[1])) in e_ln for z in ln), lern_n=len(ln),
                raster=sorted(set(cfg["raster"]) & set(ENTWURF["raster"])), lern_raster=sorted(set(cfg["lern_raster"]) & set(ENTWURF["lern_raster"])))
