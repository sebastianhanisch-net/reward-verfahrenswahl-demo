"""Konstanten: Regler, feste Annahmen, Dateinamen, Prüfsummen und Farben des Wegweisers."""
import os

HIER = os.path.dirname(os.path.abspath(__file__))
DATEN = os.path.join(HIER, "daten")

# ---- Dateien der vorgerechneten Messung (Kern-Stand und Zufalls-Seeds stehen im Dateinamen)
KERN_STAND = "kern1"                     # Kern-Kopie vom 2026-12-17 (rwv_rng, rwv_welt, rwv_loeser, rwv_lerner; SplitMix64)
SEEDS_STAND = "seeds70000-90000"         # Labyrinth-Seeds der beiden Prüfmengen
DATEI_EXAKT = os.path.join(DATEN, f"rwv_exakt_{KERN_STAND}_{SEEDS_STAND}.json")
DATEI_LERN = os.path.join(DATEN, f"rwv_lern_{KERN_STAND}_{SEEDS_STAND}.json")

# ---- Die Regel v1 ist eingefroren: SHA-256 von `rwv_regel.py` (= `messreihe_18_stueck8_regel.py`, eingetragen 2026-12-17 vor der ersten Prüfmenge).
# Eine Änderung an der Datei macht die Prüfsumme falsch (tests/test_regel.py) und die Zahlen der Demo wertlos.
REGEL_SHA256 = "836a9970bd7d6b46e07d1236220665d031b51fd0ff4c6a729ae3eeb051443314"
SIEGER_SHA256 = "d6f1f7e53c4e7881fdfde8fe9d5b6f898acf3ccd48cd20fc0785c6db72617b21"     # `rwv_sieger.py` (Auswertregel der Sieger-Mengen)

# ---- Live-Beispiel: Labyrinth, Raster und Zufalls-Seed
RASTER_WAHL = (7, 8, 9, 10, 11)          # Raster 14 würde bis 234 ms je Zelle kosten, bleibt draußen
DEFAULT_RASTER = 9
SEED_MAX, DEFAULT_SEED = 999999, 70900
P_WAHL = (0, 10, 20)                     # Rutschwahrscheinlichkeit p in Prozent (Querrichtungen), wie in der Messung
DEFAULT_P = 0

# ---- Meine Zahlen (Spezifikation): Grenzen der Regler
SCHRITT_MIN, SCHRITT_MAX, SCHRITT_STEP = -1.5, 1.0, 0.05      # Belohnung je Schritt (dicht: -1, Lebensbonus: positiv, 0: nur das Ziel zählt)
BONUS_MIN, BONUS_MAX, BONUS_STEP = 0.0, 10.0, 0.05            # Bonus fürs Näherkommen in Zielwerten (0: kein Bonus)
STRAFE_MIN, STRAFE_MAX = 0, 2000                              # Strafe für eine Gefahrzelle (wahre Kosten: 100)
PHI_ZIEL_MIN, PHI_ZIEL_MAX = -250, 0                          # Potenzial am Ziel Φ(Ziel)
LERN_MIN, LERN_MAX = 0, 3000                                  # Episoden bis Zielgüte (0: nicht gemessen); 3000 = Obergrenze der Messung

BILD_OPTIONEN = ("Der Roboter steht", "Der Roboter kommt nicht an", "Der Roboter fährt in die Gefahr",
                 "Der Roboter wartet vor der Gefahr oder nimmt einen Umweg", "Der Roboter lernt zu langsam", "Ich verlange eine Grenze")

_BASIS = dict(bild=0, p=0, schritt=-1.0, bonus=0.0, gefahr=0, strafe=100, phi=0, phizi=0, grenze=0, lern=0, raster=DEFAULT_RASTER, seed=DEFAULT_SEED)


def _preset(**kw) -> dict:
    return {**_BASIS, **kw}


# Schnellstart: jeder Fall ist eine Zelle der Messung (Familie A, B, D, C, K4k) im Labyrinth Raster 9, Zufalls-Seed 70900 (Prüfmenge 1), bis auf den Fall „Zwei Fehler“
# (Prüfmenge 2, Familie K4k, Schritt 0,2 und Strafe 1, Raster 10, Seed 91000, p = 0: der Schritt allein macht es dort schlimmer, wie in der Mini-Instanz von Hand)
PRESETS = {
    "Der Roboter wartet": _preset(bild=0, schritt=0.4),
    "Der Roboter kommt nicht an": _preset(bild=1, bonus=2.9),
    "Der Roboter fährt in die Gefahr": _preset(bild=2, gefahr=1, strafe=3),
    "Der Roboter wartet vor der Gefahr": _preset(bild=3, gefahr=1, strafe=600, p=20),
    "Zwei Fehler zugleich": _preset(bild=0, schritt=0.2, gefahr=1, strafe=1, raster=10, seed=91000),
    "Der Roboter lernt zu langsam": _preset(bild=4, schritt=0.0, lern=312),
    "Ich verlange eine Grenze": _preset(bild=5, gefahr=1, grenze=1),
}
PRESET_HELP = {
    "Der Roboter wartet": "Schritt +0,4 statt −1: Warten bringt mehr als Ankommen. Die Regel nennt den Lebensbonus und rät, den Schritt auf −1 zu setzen.",
    "Der Roboter kommt nicht an": "Ein Bonus von 2,9 für jedes Näherkommen, ohne Abzug fürs Wegfahren: Hin und her bringt mehr als Ankommen.",
    "Der Roboter fährt in die Gefahr": "Eine Strafe von nur 3 für eine Gefahrzelle bei wahren Kosten von 100: Der kürzere Weg über die Gefahr gewinnt.",
    "Der Roboter wartet vor der Gefahr": "Eine Strafe von 600 bei wahren Kosten von 100 und Rutschen (p = 20 %): Der Roboter wartet am Start und kommt nur an, weil er hin und wieder rutscht (Regret 9,77).",
    "Zwei Fehler zugleich": "Schritt +0,2 und Strafe 1: zwei Bausteine zugleich falsch. Die Regel nennt einen davon; ob ein einzelner Eingriff genügt, zeigt die Messung weiter unten.",
    "Der Roboter lernt zu langsam": "Nur das Ziel zählt, kein Schrittabzug, und das Lernen braucht im Median 312 Episoden (Tabelle: 312,5; vorgerechnet): Die Regel rät zum Schrittabzug. Das Live-Bild kennt die Lernzeit nicht und zeigt deshalb „nichts ändern“ unter den Siegern.",
    "Ich verlange eine Grenze": "Die Belohnung soll eine Grenze für die Zahl der Gefahrzellen-Betretungen halten: Dafür ist eine Strafe das falsche Werkzeug (Stück 7).",
}

# ---- Mini-Instanz von Hand (Handrechnung im Plan): 8 × 8 ohne Regale, Start (7,0), Ziel (0,7), 14 Schritte, Gefahrzelle (6,1)
MINI_R = 8
MINI_GEFAHR = (6, 1)

# ---- Farben
COLOR_FREI = "#f4f1ea"
COLOR_REGAL = "#8d6e63"
COLOR_START = "#4c78a8"
COLOR_ZIEL = "#2F6B65"
COLOR_GEFAHR = "#C0392B"
COLOR_PFAD = "#fbe7a1"
COLOR_REGEL = "#2F6B65"
COLOR_MASSSTAB = "#8a8a8a"
COLOR_FALSCH = "#C0392B"

# ---- Wiederholung der Fehlgriffs-Gruppen der Lernzeit mit anderen Lern-Seeds (tools/rwv_tabellen.py lernseed)
DATEI_LERNSEED = os.path.join(DATEN, f"rwv_lernseed_{KERN_STAND}.json")
LERNSEED_WEITERE = (13, 17)              # gespeichert ist die Messung mit Lern-Seed 7 (Prüfmenge 1) und 11 (Prüfmenge 2)
