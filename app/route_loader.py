from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal


RouteStatus = Literal["loaded", "missing", "invalid"]


@dataclass(frozen=True)
class RouteResult:
    status: RouteStatus
    map_id: str
    display_name: str = ""
    steps: list[dict[str, Any]] = field(default_factory=list)
    message: str = ""
    notes: str = ""


def load_route(routes_dir: Path, map_id: str, route_text_path: Path | None = None) -> RouteResult:
    """Load routes/{map_id}.json and report a UI-friendly status."""
    route_path = Path(routes_dir) / f"{map_id}.json"
    if not route_path.exists():
        if route_text_path is not None:
            return RouteResult(
                status="missing",
                map_id=map_id,
                message="已发现路线草稿 txt，但尚未转换为 JSON。",
            )
        return RouteResult(status="missing", map_id=map_id, message="该地图尚未配置路线提示。")

    try:
        data = json.loads(route_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return RouteResult(status="invalid", map_id=map_id, message="路线 JSON 格式错误，请检查文件。")

    if not isinstance(data, dict):
        return RouteResult(status="invalid", map_id=map_id, message="路线 JSON 格式错误，请检查文件。")

    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        return RouteResult(status="invalid", map_id=map_id, message="路线 JSON 格式错误，请检查文件。")

    normalized_steps: list[dict[str, Any]] = []
    for step in steps:
        if not isinstance(step, dict):
            return RouteResult(status="invalid", map_id=map_id, message="路线 JSON 格式错误，请检查文件。")
        normalized_steps.append(
            {
                "title": str(step.get("title", "")),
                "instruction": str(step.get("instruction", "")),
                "arrival": str(step.get("arrival", "")),
            }
        )

    return RouteResult(
        status="loaded",
        map_id=str(data.get("map_id") or map_id),
        display_name=str(data.get("display_name") or ""),
        steps=normalized_steps,
        notes=str(data.get("notes") or ""),
    )
