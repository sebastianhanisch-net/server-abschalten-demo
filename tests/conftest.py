"""Gemeinsame Einrichtung: der Wurzelordner steht im Importpfad. Die Mini-Instanzen stehen in den Tests selbst (von Hand gerechnet)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
