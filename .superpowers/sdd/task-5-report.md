Status: DONE

Commits created:
- bed77b9 Add route instruction overlay window

Implementation:
- Created app/overlay.py with OverlayWindow, TRANSPARENT_COLOR, and the requested show/hide/destroy/instruction/position/battle-mode methods.
- Kept integration out of app/ui.py as requested.
- Staged and committed only app/overlay.py.

Tests:
- RED import check before implementation: `python -c "from app.overlay import OverlayWindow"` failed with `ModuleNotFoundError: No module named 'app.overlay'`.
- Smoke test after implementation: `python -m unittest tests.test_core -v` passed, 10 tests ran.
- Fresh verification before commit: `python -m unittest tests.test_core -v` passed, 10 tests ran.

Concerns:
- None.

Review fix:
- Removed the visible battle-mode exit button from the overlay control row.
- Added a right-click context menu action labeled "退出战斗模式" when battle mode is active.
- Added a regression test confirming battle mode has no visible exit button and the context action invokes `on_exit_battle`.

Fix verification:
- Command: `python -m unittest tests.test_core -v`
- Output summary: passed, 11 tests ran.
