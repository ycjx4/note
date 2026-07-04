from pathlib import Path

from app.ui import run_app


if __name__ == "__main__":
    run_app(Path(__file__).resolve().parent)
