"""Entrada única. Não carregar módulos a partir do diretório de trabalho."""
import logging
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install
import maintenance
import power
import tools
import single

commands = {"creeper": maintenance.main, "creeper-install": install.main,
            "creeper-rollback": maintenance.rollback, "creeper-power": power.main,
            "creeper-tools": tools.main, "creeper-single": single.main,
            "creeper-welcome": tools.welcome}
name = sys.argv.pop(1)
sys.argv[0] = name
if os.geteuid():
    folder = Path(os.environ.get("XDG_STATE_HOME", Path.home()/".local/state")) / "creeper"
else:
    folder = Path("/var/log/creeper")
folder.mkdir(mode=0o700, parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                    handlers=[logging.FileHandler(folder/(name+".log")), logging.StreamHandler()])
try:
    commands[name]()
except (KeyboardInterrupt, EOFError):
    logging.warning("Interrompido")
    sys.exit(130)
except Exception as err:
    logging.error("%s", err)
    sys.exit(1)
