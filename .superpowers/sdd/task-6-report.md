Status: DONE

Summary:
- Created `app/image_viewer.py` with `RouteImageViewer`.
- Supports showing images, showing messages, resetting zoom, reporting zoom state, double-click zoom mode, mouse-wheel zoom, and drag panning while zoomed.
- Added bounded pan handling and visible-region compositing so negative pan offsets are rendered without Pillow errors.

Verification:
- `python -m unittest tests.test_core -v` passed: 11 tests.
- `python -c "from app.image_viewer import RouteImageViewer; print(RouteImageViewer.__name__)"` passed.
- PowerShell stdin check for `_paste_visible_region` with negative offsets passed.

Commit:
- `8ec544c Add zoomable route image viewer`

Concerns:
- None.

Review fix:
- Fixed label whitespace clicks while zoomed by tracking the rendered image bounds and checking click coordinates against those bounds.
- Left-clicks on the label now exit zoom when outside the actual displayed image, while clicks inside continue to start drag pan.
- Parent left-click exit behavior remains in place, and existing pan bounds are preserved.
- Added a focused headless regression test for zoomed label whitespace clicks.

Verification:
- `python -m unittest tests.test_core.RouteImageViewerTests.test_zoomed_label_click_outside_displayed_image_exits_zoom -v`
  - Red before fix: failed because `_zooming` stayed `True` for a label click outside displayed image bounds.
  - Green after fix: passed, 1 test.
- `python -m unittest tests.test_core -v` passed: 12 tests.

Commit:
- Pending.

Concerns:
- None.
