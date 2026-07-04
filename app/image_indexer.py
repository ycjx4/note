from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass(frozen=True)
class MapImage:
    map_id: str
    display_name: str
    image_path: Path
    route_text_path: Path | None = None


def scan_map_images(map_images_dir: Path, project_root: Path | None = None) -> list[MapImage]:
    """Scan map_images recursively and derive map ids from folders.

    The returned image_path is relative to project_root so the project can move
    between machines without storing absolute local素材 paths.
    """
    map_images_dir = Path(map_images_dir)
    project_root = Path(project_root) if project_root is not None else map_images_dir.parent

    if not map_images_dir.exists():
        return []

    images_by_folder: dict[Path, list[Path]] = {}
    for image_path in map_images_dir.rglob("*"):
        if image_path.is_file() and image_path.suffix.lower() in IMAGE_SUFFIXES:
            images_by_folder.setdefault(image_path.parent, []).append(image_path)

    map_images: list[MapImage] = []
    for folder in sorted(images_by_folder, key=lambda path: path.as_posix()):
        images = sorted(images_by_folder[folder], key=lambda path: path.name.casefold())
        txt_path = _first_txt_path(folder, project_root)
        folder_parts = _relative_folder_parts(folder, map_images_dir)

        for image_path in images:
            image_stem = image_path.stem
            include_stem = len(images) > 1
            id_parts = [*folder_parts, image_stem] if include_stem else folder_parts
            display_parts = [*folder_parts, image_stem] if include_stem else folder_parts

            map_images.append(
                MapImage(
                    map_id="__".join(id_parts),
                    display_name=" / ".join(display_parts),
                    image_path=_relative_path(image_path, project_root),
                    route_text_path=txt_path,
                )
            )

    return map_images


def _relative_folder_parts(folder: Path, map_images_dir: Path) -> list[str]:
    relative_folder = folder.relative_to(map_images_dir)
    return [part for part in relative_folder.parts if part]


def _first_txt_path(folder: Path, project_root: Path) -> Path | None:
    txt_files = sorted(
        (path for path in folder.iterdir() if path.is_file() and path.suffix.lower() == ".txt"),
        key=lambda path: path.name.casefold(),
    )
    if not txt_files:
        return None
    return _relative_path(txt_files[0], project_root)


def _relative_path(path: Path, project_root: Path) -> Path:
    try:
        return path.relative_to(project_root)
    except ValueError:
        return path
