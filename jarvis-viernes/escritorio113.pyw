"""Compatibilidad: los accesos directos creados con 1.13 apuntan acá. Desde 1.14 el lanzador es JARVIS.pyw."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parent / 'JARVIS.pyw'), run_name='__main__')
