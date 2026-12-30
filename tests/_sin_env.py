"""Las pruebas no leen el .env ni usan claves reales. Hay que importarlo antes que cualquier módulo de la app."""
import sys
from pathlib import Path

import dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
dotenv.load_dotenv = lambda *args, **kwargs: False
