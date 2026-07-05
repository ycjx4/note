from pathlib import Path
import sys

from app.route_importer import run_delete_cli, run_import_cli
from app.ui import run_app


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent
    if len(sys.argv) > 1 and sys.argv[1] == "import":
        run_import_cli(project_root)
    elif len(sys.argv) > 1 and sys.argv[1] == "delete":
        run_delete_cli(project_root)
    else:
        run_app(project_root)
