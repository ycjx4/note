# Route Importer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a folder importer that pairs same-name images and txt drafts, converts strict txt route drafts to JSON, and writes accepted imports into the app.

**Architecture:** Add a focused `app.route_importer` module for pure scanning, naming, parsing, and writing behavior. Add a small CLI path in `main.py` so normal UI launch remains unchanged while `python main.py import` runs the importer.

**Tech Stack:** Python standard library, `unittest`, existing project modules and image suffix constants.

---

## File Structure

- Create `app/route_importer.py`: importer dataclasses, pairing, identity derivation, strict txt parsing, accepted-pair writing, interactive CLI runner.
- Modify `main.py`: route `python main.py import` to importer CLI; keep default UI behavior.
- Create `tests/test_route_importer.py`: focused TDD coverage for importer behavior.

### Task 1: Strict Txt Parser

**Files:**
- Create: `tests/test_route_importer.py`
- Create: `app/route_importer.py`

- [ ] **Step 1: Write the failing parser tests**

```python
import unittest

from app.route_importer import parse_route_txt


class RouteTxtParserTests(unittest.TestCase):
    def test_parse_strict_four_line_steps(self):
        route = parse_route_txt("0-1\n右转\n到达1\n\n1-2\n直行\n到达2\n\n")

        self.assertEqual(
            route.steps,
            [
                {"title": "0-1", "instruction": "右转", "arrival": "到达1"},
                {"title": "1-2", "instruction": "直行", "arrival": "到达2"},
            ],
        )
        self.assertEqual(route.notes, "")

    def test_parse_leftover_text_as_notes(self):
        route = parse_route_txt("0-1\n右转\n到达1\n\n备注：撤离右转\n")

        self.assertEqual(len(route.steps), 1)
        self.assertEqual(route.notes, "备注：撤离右转")

    def test_reject_txt_without_complete_steps(self):
        with self.assertRaises(ValueError):
            parse_route_txt("备注：只有备注\n")
```

- [ ] **Step 2: Run parser tests to verify they fail**

Run: `python -m unittest tests.test_route_importer.RouteTxtParserTests -v`

Expected: import failure because `app.route_importer` does not exist.

- [ ] **Step 3: Implement minimal parser**

Create `app/route_importer.py` with:

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedRoute:
    steps: list[dict[str, str]]
    notes: str = ""


def parse_route_txt(text: str) -> ParsedRoute:
    lines = text.splitlines()
    index = 0
    steps: list[dict[str, str]] = []

    while index + 3 < len(lines):
        title = lines[index].strip()
        instruction = lines[index + 1].strip()
        arrival = lines[index + 2].strip()
        spacer = lines[index + 3].strip()
        if not title or not instruction or not arrival or spacer:
            break
        steps.append({"title": title, "instruction": instruction, "arrival": arrival})
        index += 4

    notes = "\n".join(line.strip() for line in lines[index:] if line.strip())
    if not steps:
        raise ValueError("txt file does not contain any complete route steps")
    return ParsedRoute(steps=steps, notes=notes)
```

- [ ] **Step 4: Run parser tests to verify they pass**

Run: `python -m unittest tests.test_route_importer.RouteTxtParserTests -v`

Expected: 3 tests pass.

### Task 2: Recursive Pairing and Naming

**Files:**
- Modify: `tests/test_route_importer.py`
- Modify: `app/route_importer.py`

- [ ] **Step 1: Write failing pairing tests**

Add:

```python
import tempfile
from pathlib import Path

from app.route_importer import derive_import_identity, find_route_pairs


class RoutePairingTests(unittest.TestCase):
    def test_find_pairs_recursively_and_excludes_unmatched_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "▌"
            folder = root / "侧门在上"
            folder.mkdir(parents=True)
            (folder / "下路.png").write_bytes(b"image")
            (folder / "下路.txt").write_text("0-1\n右转\n到达1\n\n", encoding="utf-8")
            (folder / "上路.png").write_bytes(b"image")
            (folder / "孤立.txt").write_text("0-1\n右转\n到达1\n\n", encoding="utf-8")

            pairs = find_route_pairs(root)

            self.assertEqual(len(pairs), 1)
            self.assertEqual(pairs[0].image_path, folder / "下路.png")
            self.assertEqual(pairs[0].txt_path, folder / "下路.txt")

    def test_derive_identity_from_source_root_final_folder_through_image_stem(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "▌"
            image_path = root / "侧门在上" / "下路.png"
            image_path.parent.mkdir(parents=True)
            image_path.write_bytes(b"image")

            identity = derive_import_identity(root, image_path)

            self.assertEqual(identity.map_id, "▌__侧门在上__下路")
            self.assertEqual(identity.display_name, "▌ / 侧门在上 / 下路")
            self.assertEqual(identity.prompt_name, "▌_侧门在上_下路")
```

- [ ] **Step 2: Run pairing tests to verify they fail**

Run: `python -m unittest tests.test_route_importer.RoutePairingTests -v`

Expected: import or attribute failure for missing pairing functions.

- [ ] **Step 3: Implement pairing and identity**

Add dataclasses `RoutePair` and `ImportIdentity`, plus `find_route_pairs()` and `derive_import_identity()`.

- [ ] **Step 4: Run pairing tests to verify they pass**

Run: `python -m unittest tests.test_route_importer.RoutePairingTests -v`

Expected: 2 tests pass.

### Task 3: Write Accepted Imports

**Files:**
- Modify: `tests/test_route_importer.py`
- Modify: `app/route_importer.py`

- [ ] **Step 1: Write failing write tests**

Add:

```python
import json

from app.route_importer import RoutePair, write_imported_pair


class RouteImportWriteTests(unittest.TestCase):
    def test_write_imported_pair_copies_image_and_writes_route_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            source_root = Path(tmp) / "▌"
            source_folder = source_root / "侧门在上"
            source_folder.mkdir(parents=True)
            image_path = source_folder / "下路.png"
            txt_path = source_folder / "下路.txt"
            image_path.write_bytes(b"image")
            txt_path.write_text("0-1\n右转\n到达1\n\n备注：撤离右转\n", encoding="utf-8")
            project_root = Path(tmp) / "project"

            result = write_imported_pair(project_root, RoutePair(image_path, txt_path), source_root)

            self.assertEqual(result.map_id, "▌__侧门在上__下路")
            written_image = project_root / "map_images" / "▌" / "侧门在上" / "下路.png"
            written_route = project_root / "routes" / "▌__侧门在上__下路.json"
            self.assertTrue(written_image.exists())
            data = json.loads(written_route.read_text(encoding="utf-8"))
            self.assertEqual(data["display_name"], "▌ / 侧门在上 / 下路")
            self.assertEqual(data["steps"][0]["instruction"], "右转")
            self.assertEqual(data["notes"], "备注：撤离右转")

    def test_write_imported_pair_refuses_existing_outputs_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            source_root = Path(tmp) / "▌"
            source_folder = source_root / "侧门在上"
            source_folder.mkdir(parents=True)
            image_path = source_folder / "下路.png"
            txt_path = source_folder / "下路.txt"
            image_path.write_bytes(b"image")
            txt_path.write_text("0-1\n右转\n到达1\n\n", encoding="utf-8")
            project_root = Path(tmp) / "project"
            route_path = project_root / "routes" / "▌__侧门在上__下路.json"
            route_path.parent.mkdir(parents=True)
            route_path.write_text("{}", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                write_imported_pair(project_root, RoutePair(image_path, txt_path), source_root)
```

- [ ] **Step 2: Run write tests to verify they fail**

Run: `python -m unittest tests.test_route_importer.RouteImportWriteTests -v`

Expected: import or attribute failure for missing write function.

- [ ] **Step 3: Implement writing**

Implement `write_imported_pair(project_root, pair, source_root, display_name=None, overwrite=False)`.

- [ ] **Step 4: Run write tests to verify they pass**

Run: `python -m unittest tests.test_route_importer.RouteImportWriteTests -v`

Expected: 2 tests pass.

### Task 4: CLI Import Entry

**Files:**
- Modify: `tests/test_route_importer.py`
- Modify: `app/route_importer.py`
- Modify: `main.py`

- [ ] **Step 1: Write failing CLI behavior tests**

Add a focused test for non-interactive summary formatting:

```python
from app.route_importer import format_pair_summary


class RouteImportCliTests(unittest.TestCase):
    def test_format_pair_summary_lists_successful_pairs(self):
        pair = RoutePair(Path("root/▌/侧门在上/下路.png"), Path("root/▌/侧门在上/下路.txt"))
        summary = format_pair_summary([pair], Path("root/▌"))

        self.assertIn("成功配对 1 对", summary)
        self.assertIn("▌_侧门在上_下路", summary)
        self.assertIn("图片：", summary)
        self.assertIn("TXT：", summary)
```

- [ ] **Step 2: Run CLI test to verify it fails**

Run: `python -m unittest tests.test_route_importer.RouteImportCliTests -v`

Expected: attribute failure for missing `format_pair_summary`.

- [ ] **Step 3: Implement CLI helpers and entry**

Add:

- `format_pair_summary(pairs, source_root)`;
- `run_import_cli(project_root)`;
- `main.py` argument routing: `python main.py import` runs importer, otherwise launches UI.

- [ ] **Step 4: Run full test suite**

Run: `python -m unittest -v`

Expected: all tests pass.

### Task 5: Documentation and Final Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Document importer usage**

Add concise instructions for:

- `python main.py import`;
- entering source folder path;
- same-folder same-stem pairing;
- strict txt format;
- generated `map_id` example.

- [ ] **Step 2: Run full verification**

Run: `python -m unittest -v`

Expected: all tests pass with zero failures and zero errors.

- [ ] **Step 3: Review git diff**

Run: `git diff --stat` and `git diff --check`.

Expected: importer module, tests, main entry, README docs, and no whitespace errors.

