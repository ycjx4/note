from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from app.image_indexer import IMAGE_SUFFIXES
from app.image_indexer import scan_map_images


@dataclass(frozen=True)
class ParsedRoute:
    steps: list[dict[str, str]]
    notes: str = ""


@dataclass(frozen=True)
class RoutePair:
    image_path: Path
    txt_path: Path


@dataclass(frozen=True)
class ImportIdentity:
    map_id: str
    display_name: str
    prompt_name: str
    output_parts: list[str]


@dataclass(frozen=True)
class ImportResult:
    map_id: str
    display_name: str
    image_path: Path
    route_path: Path


@dataclass(frozen=True)
class DeleteTargets:
    files: list[Path]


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


def find_route_pairs(source_root: Path) -> list[RoutePair]:
    source_root = Path(source_root)
    if not source_root.exists() or not source_root.is_dir():
        raise FileNotFoundError(f"source folder does not exist: {source_root}")

    images_by_key: dict[tuple[Path, str], Path] = {}
    txt_by_key: dict[tuple[Path, str], Path] = {}

    for path in source_root.rglob("*"):
        if not path.is_file():
            continue
        key = (path.parent, path.stem.casefold())
        suffix = path.suffix.lower()
        if suffix in IMAGE_SUFFIXES:
            images_by_key[key] = path
        elif suffix == ".txt":
            txt_by_key[key] = path

    pairs: list[RoutePair] = []
    for key in sorted(images_by_key, key=lambda item: (item[0].as_posix(), item[1])):
        txt_path = txt_by_key.get(key)
        if txt_path is not None:
            pairs.append(RoutePair(image_path=images_by_key[key], txt_path=txt_path))
    return pairs


def derive_import_identity(source_root: Path, image_path: Path) -> ImportIdentity:
    source_root = Path(source_root)
    image_path = Path(image_path)
    relative_image = image_path.relative_to(source_root)
    parts = [source_root.name, *relative_image.with_suffix("").parts]
    return ImportIdentity(
        map_id="__".join(parts),
        display_name=" / ".join(parts),
        prompt_name="_".join(parts),
        output_parts=parts,
    )


def write_imported_pair(
    project_root: Path,
    pair: RoutePair,
    source_root: Path,
    display_name: str | None = None,
    overwrite: bool = False,
) -> ImportResult:
    project_root = Path(project_root)
    identity = derive_import_identity(source_root, pair.image_path)
    parsed_route = parse_route_txt(pair.txt_path.read_text(encoding="utf-8"))

    output_image = project_root / "map_images" / Path(*identity.output_parts).with_suffix(pair.image_path.suffix)
    output_route = project_root / "routes" / f"{identity.map_id}.json"

    if not overwrite:
        existing = [path for path in (output_image, output_route) if path.exists()]
        if existing:
            raise FileExistsError(f"output already exists: {existing[0]}")

    output_image.parent.mkdir(parents=True, exist_ok=True)
    output_route.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(pair.image_path, output_image)

    route_data: dict[str, object] = {
        "map_id": identity.map_id,
        "display_name": display_name or identity.display_name,
        "steps": parsed_route.steps,
    }
    if parsed_route.notes:
        route_data["notes"] = parsed_route.notes

    output_route.write_text(json.dumps(route_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ImportResult(
        map_id=identity.map_id,
        display_name=display_name or identity.display_name,
        image_path=output_image,
        route_path=output_route,
    )


def format_pair_summary(pairs: list[RoutePair], source_root: Path) -> str:
    lines = [f"成功配对 {len(pairs)} 对："]
    for index, pair in enumerate(pairs, start=1):
        identity = derive_import_identity(source_root, pair.image_path)
        lines.extend(
            [
                f"{index}. {identity.prompt_name}",
                f"   图片：{pair.image_path}",
                f"   TXT：{pair.txt_path}",
            ]
        )
    return "\n".join(lines)


def run_import_cli(project_root: Path) -> None:
    raw_source = input("请输入包含图片和 txt 的文件夹地址：").strip().strip('"')
    source_root = Path(raw_source)

    try:
        pairs = find_route_pairs(source_root)
    except FileNotFoundError as error:
        print(error)
        return

    if not pairs:
        print("未找到成功配对的图片和 txt。")
        return

    print(format_pair_summary(pairs, source_root))

    for pair in pairs:
        identity = derive_import_identity(source_root, pair.image_path)
        print()
        print(f"准备写入：{identity.prompt_name}")
        print(f"脚本中显示名称：{identity.display_name}")
        print(f"map_id：{identity.map_id}")
        answer = input("是否写入这一对？[y/N] ").strip().casefold()
        if answer not in {"y", "yes"}:
            print("已跳过。")
            continue

        custom_name = input("自定义显示名称（直接回车使用默认）：").strip()
        overwrite = False
        try:
            result = write_imported_pair(
                project_root,
                pair,
                source_root,
                display_name=custom_name or None,
                overwrite=overwrite,
            )
        except FileExistsError as error:
            print(error)
            overwrite_answer = input("输出已存在，是否覆盖？[y/N] ").strip().casefold()
            if overwrite_answer not in {"y", "yes"}:
                print("已跳过。")
                continue
            result = write_imported_pair(
                project_root,
                pair,
                source_root,
                display_name=custom_name or None,
                overwrite=True,
            )
        except ValueError as error:
            print(f"txt 解析失败：{error}")
            continue

        print(f"已写入图片：{result.image_path}")
        print(f"已写入路线：{result.route_path}")


def collect_delete_targets(project_root: Path, query: str) -> DeleteTargets:
    project_root = Path(project_root)
    query = query.strip()
    if not query:
        return DeleteTargets(files=[])

    map_images_dir = project_root / "map_images"
    routes_dir = project_root / "routes"
    files: set[Path] = set()
    matched_map_ids: set[str] = set()

    for map_image in scan_map_images(map_images_dir, project_root):
        searchable = "\n".join([map_image.map_id, map_image.display_name, str(map_image.image_path)])
        if query in searchable:
            matched_map_ids.add(map_image.map_id)
            files.add(project_root / map_image.image_path)

    route_prefixes = set(matched_map_ids)
    route_prefixes.add(query)
    if routes_dir.exists():
        for route_path in routes_dir.glob("*.json"):
            route_stem = route_path.stem
            if any(route_stem == prefix or route_stem.startswith(f"{prefix}__") for prefix in route_prefixes):
                files.add(route_path)

    return DeleteTargets(files=sorted(files, key=lambda path: path.as_posix()))


def delete_targets(project_root: Path, targets: DeleteTargets) -> None:
    project_root = Path(project_root).resolve()
    map_images_dir = project_root / "map_images"

    deleted_image_parents: set[Path] = set()
    for target in targets.files:
        resolved = Path(target).resolve()
        if not resolved.is_relative_to(project_root):
            raise ValueError(f"refusing to delete outside project root: {target}")
        if not resolved.exists() or not resolved.is_file():
            continue
        if resolved.is_relative_to(map_images_dir):
            deleted_image_parents.add(resolved.parent)
        resolved.unlink()

    for folder in sorted(deleted_image_parents, key=lambda path: len(path.parts), reverse=True):
        current = folder
        while current != map_images_dir and current.is_relative_to(map_images_dir):
            try:
                current.rmdir()
            except OSError:
                break
            current = current.parent


def format_delete_summary(targets: DeleteTargets) -> str:
    if not targets.files:
        return "未找到匹配的地图相关文件。"

    lines = [f"将删除 {len(targets.files)} 个文件："]
    for path in targets.files:
        lines.append(f"- {path}")
    return "\n".join(lines)


def run_delete_cli(project_root: Path) -> None:
    query = input("请输入要删除的 map_id、显示名称片段或前缀：").strip()
    targets = collect_delete_targets(project_root, query)
    print(format_delete_summary(targets))
    if not targets.files:
        return

    answer = input("确认删除以上文件？输入 delete 确认：").strip()
    if answer != "delete":
        print("已取消。")
        return

    delete_targets(project_root, targets)
    print("删除完成。")
