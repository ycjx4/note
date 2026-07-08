# Toolbox Overlay Design

## Context

The app is a local Tkinter route hint tool for Identity V route notes. The
current version lets the user choose a map image, load `routes/{map_id}.json`,
view the route image, and move between route steps with previous and next
buttons.

The next milestone focuses on play-time usability. The game may be full screen,
so the route hint tool needs a small always-on-top overlay and global keyboard
controls that continue working while the game has focus.

Route prompt text is still experimental and will change often. The UI must keep
route instructions data-driven: `instruction` stays in JSON route files, and no
route wording is hardcoded into UI logic.

## Goals

- Add a toolbox in the main window for play-time controls.
- Add an always-on-top overlay that shows only the current route
  `instruction`.
- Add previous and next arrow controls below the overlay instruction.
- Highlight overlay arrow click areas on hover, using a yellow border.
- Let the user configure a global next-step hotkey.
- Let the user configure rapid-press next-step behavior for any key.
- Let the user configure the rapid-press trigger count.
- Add a battle mode that hides the main window, shows the overlay, and enables
  global keyboard controls.
- Add a 300 ms anti-misfire cooldown for keyboard-triggered step changes.
- Add a way to reload the current route JSON so experimental `instruction`
  wording can be edited and checked without restarting the app.
- Allow route images to be zoomed with the mouse wheel after double-clicking the
  image, dragged while zoomed, and exited by clicking outside the image.
- Provide guidance for syncing validated route assets to GitHub.

## Non-Goals

- Do not read game memory, inspect the game process, or automate game actions.
- Do not implement visual recognition or automatic map detection.
- Do not hardcode route prompt wording in Python code.
- Do not require all imported raw materials to be committed to GitHub.
- Do not implement complex overlay presets in the first implementation beyond a
  fixed battle mode action.

## Recommended Approach

Use the existing Tkinter app as the main control surface and add small focused
modules around it:

- `OverlayWindow`: owns the always-on-top overlay UI.
- `ToolboxState`: stores in-memory toolbox settings and normalization rules.
- `GlobalHotkeyController`: wraps global keyboard registration and rapid-press
  detection.

All navigation paths call the same application methods for previous and next
step changes. This keeps the main route panel, overlay text, and progress state
in sync.

## Main Window Toolbox

The toolbox replaces the current reserved text in the bottom area.

Controls:

- `显示悬浮窗`: toggles the overlay window.
- `进入战斗模式`: hides the main window, shows the overlay, and enables global
  keyboard controls.
- `重置悬浮窗位置`: returns the overlay to a predictable default location.
- `刷新当前路线`: reloads the selected map's route JSON after prompt text edits.
- `下一步热键`: configures a global key for immediate next-step navigation.
- `启用连按`: toggles rapid-press detection.
- `连按键`: configures the key used for rapid-press next-step navigation.
- `连按次数`: configures the number of rapid presses required.
- A status label reports whether global hotkeys are active or unavailable.

Default settings:

- Overlay: off.
- Next-step hotkey: `f8`.
- Rapid press: on.
- Rapid-press key: `f`.
- Rapid-press count: `5`.
- Rapid-press window: `1.2` seconds.
- Keyboard cooldown: `300` ms.
- Overlay font size: `22`.
- Overlay text color: white.
- Overlay hover border color: yellow.

If the same key is configured as both the immediate next-step hotkey and the
rapid-press key, the rapid-press rule wins for that key. This avoids a single
press accidentally triggering immediate navigation.

## Overlay Window

The overlay is a separate `tk.Toplevel` window.

Content:

- One instruction label that shows only the current route `instruction`.
- A lower row with left and right arrow click targets.
- The left arrow calls previous step.
- The right arrow calls next step.

Behavior:

- The window stays on top of other windows.
- It starts with a nearly transparent visual treatment.
- It remains draggable or has a clear way to reposition it.
- Arrow targets show a yellow border while hovered.
- The overlay updates whenever route state changes or a new map is selected.
- The overlay updates after the current route JSON is reloaded.
- If no route step is available, the overlay shows an empty string or a short
  neutral fallback such as `未选择路线`.

Transparency strategy:

- First try a Windows-friendly transparent-color approach so only the text and
  arrow controls remain visible.
- If that is unreliable on the local Tk/Windows combination, fall back to a
  semi-transparent dark background with high-contrast white text.
- Text readability matters more than full background invisibility.

Click-through behavior is excluded from the first implementation. It can make
the overlay harder to move or close safely.

## Global Keyboard Controls

Use the `keyboard` package as the first implementation dependency.

Reasons:

- It supports global hotkeys while another app has focus.
- It can listen for single-key events needed by rapid-press detection.
- It keeps the implementation simpler than an external AutoHotkey companion.

Expected dependency:

```text
keyboard>=0.13
```

If `keyboard` cannot register hooks, the app must continue running. The toolbox
status label should explain that global hotkeys are unavailable and suggest
running as administrator or disabling hotkey features.

Thread safety:

- Keyboard callbacks must not mutate Tkinter widgets directly.
- Keyboard callbacks schedule UI work with `root.after(0, ...)`.
- The UI thread performs the actual route state change and render refresh.

Rapid-press behavior:

- The rapid-press key is configurable.
- The required press count is configurable and normalized to at least `2`.
- The default rule is five presses inside `1.2` seconds.
- Once the count is reached, trigger one next-step action and clear the current
  press buffer.
- Keyboard-triggered next-step actions respect the 300 ms cooldown.
- Manual clicks in the main window or overlay do not use the keyboard cooldown.

## Battle Mode

Battle mode is a fixed first-version preset for play.

Entering battle mode:

- Hide the main window with `withdraw()`.
- Show the overlay.
- Enable global hotkey and rapid-press listeners using current toolbox settings.

Exiting battle mode:

- Provide a reliable overlay control or context action to exit battle mode.
- Restore the main window.
- Keep the current route and step position unchanged.

The first implementation does not persist multiple named battle presets.
Preset persistence can be added after real play feedback.

## Image Zoom

Image zoom is local to the currently selected route image.

Behavior:

- Double-clicking the image enters zoom mode.
- While zoom mode is active, the mouse wheel changes the zoom level.
- While zoom mode is active, dragging the image pans the zoomed view.
- Clicking outside the image exits zoom mode.
- Zooming does not modify the source image file.
- Selecting a different map resets zoom state.

Initial scope:

- Zoom around the image center until the user drags the view.
- Clamp zoom to a practical range such as 0.5x to 4x.
- Keep pan offsets bounded enough that the image cannot be dragged completely
  out of view.

## Data Flow

All route navigation goes through one shared path:

1. A control requests previous or next navigation.
2. `RouteState` updates the current index within bounds.
3. The main route panel re-renders.
4. The overlay instruction re-renders.
5. Progress text updates.

Navigation sources:

- Main window previous and next buttons.
- Overlay left and right arrows.
- Global next-step hotkey.
- Rapid-press trigger.

This prevents overlay and main-window state from drifting apart.

Route reload flow:

1. The user edits `routes/{map_id}.json` outside the app.
2. The user clicks `刷新当前路线`.
3. The app reloads the current route JSON.
4. The app keeps the current step index when it is still within bounds.
5. If the edited route has fewer steps, the index clamps to the last step.
6. The main route panel and overlay re-render from the edited instruction text.

## Error Handling

- Missing routes keep the current main-window message behavior.
- The overlay shows no route instruction when no route step is loaded.
- Route reload errors reuse the existing invalid or missing route messages.
- Invalid hotkey settings disable that specific listener and show a toolbox
  status message.
- Rapid-press count values below `2` normalize to `2`.
- Global keyboard registration failure does not crash the app.
- Overlay transparency failure falls back to a readable semi-transparent
  background.
- Program exit unregisters global keyboard listeners.

## Testing

Automated tests:

- Keep current `RouteState` bounds tests.
- Add tests for toolbox setting normalization.
- Add tests for rapid-press counting against injected key events and time
  values.
- Add tests that same-key immediate hotkey and rapid-press settings choose the
  rapid-press rule.
- Add tests that keyboard event handlers call the supplied next-step callback
  through a scheduler abstraction rather than touching UI widgets directly.

Manual verification:

- Main window next and previous controls still work.
- Overlay arrows update the same route state as the main window.
- Overlay hover border changes to yellow.
- Overlay text updates when the current step changes.
- Global next-step hotkey works while another app has focus.
- Rapid-press next-step works while another app has focus.
- Battle mode hides the main window and can be exited reliably.
- Image zoom starts on double-click, responds to the wheel, and exits when
  clicking outside the image.
- Dragging while zoomed pans the enlarged image without moving or editing the
  source image file.

## GitHub Asset Sync Guidance

Validated `routes/*.json` files should be committed. They are small, reviewable,
and central to the app.

Validated `map_images/` files should also be committed when they are required to
run or verify the route hints. The app is image-driven, so keeping known-good
images in the repository improves reproducibility.

Before committing imported assets:

- Remove or intentionally keep route draft `.txt` files according to the current
  workflow.
- Check for duplicate or incorrectly named images.
- Check for personal information or private screenshots.
- Avoid committing raw import folders or unrelated temporary files.

Git LFS is not needed unless the image set becomes large enough to make normal
clone and diff workflows uncomfortable.

## Future Ideas

These are intentionally outside the first implementation unless play feedback
makes them necessary:

- Named battle-mode presets.
- Overlay font, color, opacity, and position persistence in `settings.json`.
- Overlay fade-in, flash-on-next-step, or danger-color effects.
- Click-through overlay mode.
- Hotkeys for previous step as well as next step.
