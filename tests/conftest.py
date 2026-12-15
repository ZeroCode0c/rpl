import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Aislar las pruebas de la configuración real del usuario (~/.config/rpl): sin esto, un
# idioma guardado cambiaría los mensajes que algunas pruebas comprueban.
import os
import tempfile

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="rpl-test-config-")
