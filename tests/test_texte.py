"""Zwei Fassungen desselben Textes (App und README) werden verglichen, nicht von Hand synchron gehalten: Annahmen und Fachbegriffe.

Dazu: die Texte von App, README und Modulen enthalten keine Planungswörter."""

import re
from pathlib import Path

import sva_constants as C

WURZEL = Path(__file__).resolve().parent.parent
PLANUNGSWOERTER = re.compile(r"Einzelplan|Vormessung|Zuschnitt|Phase 0|\bZ[0-9]\b|\bB[0-9]{2}\b|läuft lokal|trägt|tragen|Saatwert", re.I)


def test_annahmen_der_app_stehen_woertlich_in_der_readme():
    readme = (WURZEL / "README.md").read_text(encoding="utf-8")
    assert C.ANNAHMEN_MARKDOWN.strip() in readme


def test_keine_planungswoerter_in_app_readme_und_modulen():
    for pfad in [WURZEL / "app.py", WURZEL / "README.md", *WURZEL.glob("sva_*.py"), *(WURZEL / "tools").glob("sva_*.py")]:
        treffer = PLANUNGSWOERTER.findall(pfad.read_text(encoding="utf-8"))
        assert not treffer, (pfad.name, treffer)

