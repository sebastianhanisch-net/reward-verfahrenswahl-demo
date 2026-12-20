"""Gemeinsame Einstellungen und Fixtures: BLAS auf einem Thread (vor dem ersten numpy-Import), die Mini-Instanzen von Hand (DEMO-PLAYBOOK §1b)."""
import os
import sys
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import rwv_eingriffe as K  # noqa: E402
import rwv_welt as W  # noqa: E402


@pytest.fixture(scope="session")
def mini_leer():
    """8 × 8 ohne Regale, Start (7,0), Ziel (0,7), 14 Schritte, p = 0 (Handrechnung im Plan, Abschnitt „Mini-Instanz von Hand“)."""
    return W.baue_welt(np.zeros((8, 8), dtype=bool), p=0.0)


@pytest.fixture(scope="session")
def mini_gefahr(mini_leer):
    """Dieselbe Welt mit einer Gefahrzelle bei (6,1)."""
    return K.setze_gefahr(mini_leer, [(6, 1)], absorbierend=True)
