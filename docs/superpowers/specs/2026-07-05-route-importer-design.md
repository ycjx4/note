# Route Importer Design

## Goal

Add an importer for external route asset folders. The user enters a folder path, the importer recursively finds image and txt files with matching names in the same folder, lists successful pairs, converts each txt route draft to JSON, and asks whether to write each paired image and route into the app.

## Source Folder Rules

The user provides a folder path. The final folder name of that path is part of the generated route identity.

Example source root:

```text
D:\加页\...\▌
```

Example paired files:

```text
D:\加页\...\▌\侧门在上\下路.png
D:\加页\...\▌\侧门在上\下路.txt
```

Default generated identity:

```text
display label: ▌ / 侧门在上 / 下路
display prompt name: ▌_侧门在上_下路
map_id: ▌__侧门在上__下路
```

The separator is only structural. The important preserved data is the first symbol folder and the Chinese route content.

## Pairing

The importer scans recursively under the source root.

It pairs files only when all of these are true:

- The files are in the same folder.
- One file is an image with suffix `.png`, `.jpg`, `.jpeg`, or `.webp`.
- One file is a `.txt`.
- The image stem and txt stem are identical.

The importer lists successful pairs before writing anything. Unpaired files are not written.

If multiple valid pairs exist in the same folder, each pair is listed and handled independently.

## Txt Parsing

Txt parsing is strict. A route step is read as four lines:

```text
title
instruction
arrival

```

The fourth line is blank and ignored.

The parser does not support multi-line instructions. Text outside complete four-line route groups is treated as notes when present. Notes are written to the top-level `notes` field in the generated route JSON.

Generated JSON shape:

```json
{
  "map_id": "▌__侧门在上__下路",
  "display_name": "▌ / 侧门在上 / 下路",
  "steps": [
    {
      "title": "0-1",
      "instruction": "右转",
      "arrival": "到达1"
    }
  ],
  "notes": "备注内容"
}
```

If no notes exist, the `notes` field can be omitted.

## Write Flow

For each successful pair, the importer asks the user whether to write it.

Prompt behavior:

- Show the image path and txt path.
- Show the default script display name.
- Show the default `map_id`.
- Allow the user to enter a custom display name.

When the user accepts a pair:

- Copy the image into `map_images/` using folder parts derived from the final source root folder through the pair name.
- Write the converted route JSON to `routes/{map_id}.json`.
- Preserve the app's current route loading format.

When the user skips a pair, no files are written for that pair.

## Components

Add `app/route_importer.py` with pure functions for:

- scanning and pairing source files;
- deriving default names from source root and file path;
- parsing txt content into route JSON data;
- writing accepted imports into `map_images/` and `routes/`.

Add tests for those pure functions in `tests/test_core.py` or a new importer test file.

Expose the feature through a simple CLI path. The existing Tkinter UI should keep working unchanged.

## Errors

The importer should report clear messages for:

- source folder does not exist;
- no successful pairs found;
- txt file cannot be parsed into any complete route steps;
- output route JSON already exists;
- output image already exists.

For existing output files, the conservative default is to skip unless the user explicitly confirms overwrite.

## Testing

Add tests before implementation for:

- recursive pairing with multiple pairs in one folder;
- pair identity from source root final folder through image stem;
- strict four-line txt parsing;
- notes written from leftover non-step text;
- unmatched images or txt files excluded from successful pairs.

