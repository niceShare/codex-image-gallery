#!/usr/bin/env python3
"""Codex 本地图库服务器。

默认只监听本机地址，扫描用户配置的图片目录，提供缩略图、元数据、收藏与安全回收站接口。
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageOps

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


APP_DIR = Path(__file__).resolve().parent
APP_HOME_ROOT = APP_DIR.parent.resolve()
LEGACY_STATE_DIR = APP_HOME_ROOT / ".codex-image-library"
DEFAULT_STATE_DIR = (
    LEGACY_STATE_DIR if LEGACY_STATE_DIR.exists() else Path.home() / ".codex-image-gallery"
)
DEFAULT_LIBRARY_ROOT = Path(
    os.environ.get(
        "CODEX_IMAGE_ROOT",
        APP_HOME_ROOT if LEGACY_STATE_DIR.exists() else Path.home() / "Pictures",
    )
).expanduser().resolve()
STATIC_DIR = APP_DIR / "static"
STATE_DIR = Path(
    os.environ.get("CODEX_IMAGE_STATE_DIR", DEFAULT_STATE_DIR)
).expanduser().resolve()
THUMB_DIR = STATE_DIR / "thumbs"
TRASH_DIR = STATE_DIR / "trash"
STATE_FILE = STATE_DIR / "state.json"
TRASH_FILE = STATE_DIR / "trash.json"
PATHS_FILE = STATE_DIR / "paths.json"
APP_VERSION = "1.1.0"

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}
SKIP_DIRECTORY_NAMES = {
    APP_DIR.name,
    ".codex-image-library",
    ".codex-image-gallery",
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
}
MAX_JSON_BYTES = 6 * 1024 * 1024
MAX_BATCH_ITEMS = 1000
THUMBNAIL_WORKERS = threading.BoundedSemaphore(3)

INDEX_LOCK = threading.RLock()
STATE_LOCK = threading.RLock()
INDEX: list[dict[str, Any]] = []
INDEX_BY_KEY: dict[str, dict[str, Any]] = {}
FAVORITES: set[str] = set()
CUSTOM_TAGS: dict[str, list[str]] = {}
TRASH_ITEMS: list[dict[str, Any]] = []
SCAN_PATHS: list[dict[str, str]] = []
DEFAULT_PATH_ID = ""
SCAN_INFO: dict[str, Any] = {
    "scannedAt": None,
    "total": 0,
    "totalBytes": 0,
    "categories": [],
    "folders": [],
}


def ensure_state_dirs() -> None:
    for directory in (STATE_DIR, THUMB_DIR, TRASH_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default: Any) -> Any:
    try:
        if not path.exists() or path.stat().st_size > MAX_JSON_BYTES:
            return default
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return default


def write_json_atomic(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
    temporary.replace(path)


def normalized_scan_path(value: str) -> Path:
    cleaned = str(value or "").strip()
    if not cleaned:
        raise ValueError("扫描路径不能为空")
    return Path(cleaned).expanduser().resolve(strict=False)


def is_loopback_host(value: str) -> bool:
    host = str(value or "").strip().strip("[]").casefold()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def path_id_for(path: Path) -> str:
    return "root-" + hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:12]


def default_path_entry(path: Path) -> dict[str, str]:
    return {
        "id": path_id_for(path),
        "path": str(path),
        "label": path.name or "Codex 图片",
    }


def load_scan_path_config() -> None:
    global SCAN_PATHS, DEFAULT_PATH_ID
    value = load_json(PATHS_FILE, None)
    entries: list[dict[str, str]] = []
    default_id = ""
    if isinstance(value, dict):
        default_id = str(value.get("defaultId", ""))
        for item in value.get("paths", []):
            if not isinstance(item, dict):
                continue
            try:
                path = normalized_scan_path(str(item.get("path", "")))
            except ValueError:
                continue
            entry_id = str(item.get("id", "")).strip() or path_id_for(path)
            label = str(item.get("label", "")).strip() or path.name or "图片目录"
            if any(existing["path"] == str(path) for existing in entries):
                continue
            entries.append({"id": entry_id, "path": str(path), "label": label})
    if not entries:
        entries = [default_path_entry(DEFAULT_LIBRARY_ROOT)]
    if default_id not in {entry["id"] for entry in entries}:
        default_id = entries[0]["id"]
    with STATE_LOCK:
        SCAN_PATHS = entries
        DEFAULT_PATH_ID = default_id
        persist_scan_paths()


def persist_scan_paths() -> None:
    with STATE_LOCK:
        write_json_atomic(
            PATHS_FILE,
            {"defaultId": DEFAULT_PATH_ID, "paths": SCAN_PATHS},
        )


def configured_paths() -> list[dict[str, str]]:
    with STATE_LOCK:
        paths = [dict(item) for item in SCAN_PATHS]
        default_id = DEFAULT_PATH_ID
    return sorted(paths, key=lambda item: item["id"] != default_id)


def default_root_path() -> Path:
    with STATE_LOCK:
        entry = next((item for item in SCAN_PATHS if item["id"] == DEFAULT_PATH_ID), None)
        return Path(entry["path"]) if entry else DEFAULT_LIBRARY_ROOT


def serialize_scan_paths() -> list[dict[str, Any]]:
    with INDEX_LOCK:
        counts: dict[str, int] = {}
        byte_counts: dict[str, int] = {}
        for record in INDEX:
            root_id = record["rootId"]
            counts[root_id] = counts.get(root_id, 0) + 1
            byte_counts[root_id] = byte_counts.get(root_id, 0) + record["bytes"]
    with STATE_LOCK:
        default_id = DEFAULT_PATH_ID
        paths = [dict(item) for item in SCAN_PATHS]
    return [
        {
            **item,
            "isDefault": item["id"] == default_id,
            "exists": Path(item["path"]).is_dir(),
            "imageCount": counts.get(item["id"], 0),
            "sizeLabel": display_size(byte_counts.get(item["id"], 0)),
        }
        for item in sorted(paths, key=lambda item: item["id"] != default_id)
    ]


def add_scan_path(path_value: str, label_value: str = "", make_default: bool = False) -> dict[str, str]:
    global DEFAULT_PATH_ID
    path = normalized_scan_path(path_value)
    with STATE_LOCK:
        if any(item["path"] == str(path) for item in SCAN_PATHS):
            raise ValueError("这个扫描目录已经存在")
        entry = {
            "id": f"root-{uuid.uuid4().hex[:12]}",
            "path": str(path),
            "label": label_value.strip() or path.name or "图片目录",
        }
        SCAN_PATHS.append(entry)
        if make_default:
            DEFAULT_PATH_ID = entry["id"]
        persist_scan_paths()
        return dict(entry)


def update_scan_path(
    item_id: str,
    path_value: str,
    label_value: str = "",
    make_default: bool = False,
) -> dict[str, str]:
    global DEFAULT_PATH_ID
    path = normalized_scan_path(path_value)
    with STATE_LOCK:
        entry = next((item for item in SCAN_PATHS if item["id"] == item_id), None)
        if not entry:
            raise FileNotFoundError("扫描目录记录不存在")
        if any(item["id"] != item_id and item["path"] == str(path) for item in SCAN_PATHS):
            raise ValueError("这个扫描目录已经存在")
        entry["path"] = str(path)
        entry["label"] = label_value.strip() or path.name or "图片目录"
        if make_default:
            DEFAULT_PATH_ID = item_id
        persist_scan_paths()
        return dict(entry)


def set_default_scan_path(item_id: str) -> None:
    global DEFAULT_PATH_ID
    with STATE_LOCK:
        if not any(item["id"] == item_id for item in SCAN_PATHS):
            raise FileNotFoundError("扫描目录记录不存在")
        DEFAULT_PATH_ID = item_id
        persist_scan_paths()


def delete_scan_path(item_id: str) -> None:
    global DEFAULT_PATH_ID
    with STATE_LOCK:
        if len(SCAN_PATHS) <= 1:
            raise ValueError("至少需要保留一个扫描目录")
        if not any(item["id"] == item_id for item in SCAN_PATHS):
            raise FileNotFoundError("扫描目录记录不存在")
        SCAN_PATHS[:] = [item for item in SCAN_PATHS if item["id"] != item_id]
        if DEFAULT_PATH_ID == item_id:
            DEFAULT_PATH_ID = SCAN_PATHS[0]["id"]
        persist_scan_paths()


def normalize_custom_tags(value: Any) -> list[str]:
    if isinstance(value, str):
        candidates = re.split(r"[,，;；\n]+", value)
    elif isinstance(value, list):
        candidates = [item for item in value if isinstance(item, str)]
    else:
        candidates = []
    tags: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        tag = re.sub(r"\s+", " ", candidate.strip().lstrip("#").strip())[:40]
        identity = tag.casefold()
        if not tag or identity in seen:
            continue
        tags.append(tag)
        seen.add(identity)
        if len(tags) >= 20:
            break
    return tags


def load_persistent_state() -> None:
    global FAVORITES, CUSTOM_TAGS, TRASH_ITEMS
    ensure_state_dirs()
    load_scan_path_config()
    state = load_json(STATE_FILE, {"favorites": []})
    trash = load_json(TRASH_FILE, [])
    with STATE_LOCK:
        FAVORITES = {
            str(item)
            for item in state.get("favorites", [])
            if isinstance(item, str)
        } if isinstance(state, dict) else set()
        raw_tags = state.get("tags", {}) if isinstance(state, dict) else {}
        CUSTOM_TAGS = {
            str(key): tags
            for key, value in raw_tags.items()
            if isinstance(key, str) and (tags := normalize_custom_tags(value))
        } if isinstance(raw_tags, dict) else {}
        TRASH_ITEMS = trash if isinstance(trash, list) else []


def persist_user_state() -> None:
    with STATE_LOCK:
        write_json_atomic(
            STATE_FILE,
            {
                "favorites": sorted(FAVORITES),
                "tags": {key: value for key, value in sorted(CUSTOM_TAGS.items())},
            },
        )


def persist_favorites() -> None:
    persist_user_state()


def set_custom_tags(record_key: str, value: Any) -> list[str]:
    if not record_for_key(record_key):
        raise FileNotFoundError("图片不存在")
    tags = normalize_custom_tags(value)
    with STATE_LOCK:
        if tags:
            CUSTOM_TAGS[record_key] = tags
        else:
            CUSTOM_TAGS.pop(record_key, None)
        persist_user_state()
    return tags


def normalize_record_keys(value: Any) -> list[str]:
    if not isinstance(value, list):
        raise ValueError("图片列表格式不正确")
    keys: list[str] = []
    seen: set[str] = set()
    for item in value:
        key = str(item or "").strip()
        if not key or key in seen:
            continue
        keys.append(key)
        seen.add(key)
        if len(keys) > MAX_BATCH_ITEMS:
            raise ValueError(f"单次最多处理 {MAX_BATCH_ITEMS} 张图片")
    if not keys:
        raise ValueError("请至少选择一张图片")
    return keys


def add_custom_tags_to_records(keys_value: Any, tags_value: Any) -> dict[str, Any]:
    keys = normalize_record_keys(keys_value)
    new_tags = normalize_custom_tags(tags_value)
    if not new_tags:
        raise ValueError("请至少输入一个有效标签")
    with INDEX_LOCK:
        available_keys = set(INDEX_BY_KEY)
    valid_keys = [key for key in keys if key in available_keys]
    if not valid_keys:
        raise FileNotFoundError("选择的图片已不存在")

    changed = 0
    with STATE_LOCK:
        for key in valid_keys:
            current = list(CUSTOM_TAGS.get(key, []))
            merged = normalize_custom_tags(current + new_tags)
            if merged == current:
                continue
            CUSTOM_TAGS[key] = merged
            changed += 1
        if changed:
            persist_user_state()
    return {
        "updated": changed,
        "matched": len(valid_keys),
        "missing": len(keys) - len(valid_keys),
        "tags": new_tags,
    }


def custom_tag_summary() -> list[dict[str, Any]]:
    with INDEX_LOCK:
        available_keys = set(INDEX_BY_KEY)
    with STATE_LOCK:
        records = {
            key: list(tags)
            for key, tags in CUSTOM_TAGS.items()
            if key in available_keys
        }
    summary: dict[str, dict[str, Any]] = {}
    for tags in records.values():
        for tag in tags:
            identity = tag.casefold()
            entry = summary.setdefault(identity, {"name": tag, "count": 0})
            entry["count"] += 1
    return sorted(
        summary.values(),
        key=lambda item: (-item["count"], item["name"].casefold()),
    )


def custom_tagged_image_count() -> int:
    with INDEX_LOCK:
        available_keys = set(INDEX_BY_KEY)
    with STATE_LOCK:
        return sum(1 for key in available_keys if CUSTOM_TAGS.get(key))


def single_custom_tag(value: Any, field_name: str) -> str:
    tags = normalize_custom_tags(value)
    if len(tags) != 1:
        raise ValueError(f"{field_name}必须是一个有效标签")
    return tags[0]


def rename_custom_tag(old_value: Any, new_value: Any) -> int:
    old_tag = single_custom_tag(old_value, "原标签")
    new_tag = single_custom_tag(new_value, "新标签")
    old_identity = old_tag.casefold()
    changed = 0
    with STATE_LOCK:
        for key, tags in list(CUSTOM_TAGS.items()):
            if not any(tag.casefold() == old_identity for tag in tags):
                continue
            updated: list[str] = []
            seen: set[str] = set()
            for tag in tags:
                candidate = new_tag if tag.casefold() == old_identity else tag
                identity = candidate.casefold()
                if identity in seen:
                    continue
                seen.add(identity)
                updated.append(candidate)
            CUSTOM_TAGS[key] = updated
            changed += 1
        if not changed:
            raise FileNotFoundError("标签不存在")
        persist_user_state()
    return changed


def delete_custom_tag(value: Any) -> int:
    tag = single_custom_tag(value, "标签")
    identity = tag.casefold()
    changed = 0
    with STATE_LOCK:
        for key, tags in list(CUSTOM_TAGS.items()):
            updated = [item for item in tags if item.casefold() != identity]
            if len(updated) == len(tags):
                continue
            changed += 1
            if updated:
                CUSTOM_TAGS[key] = updated
            else:
                CUSTOM_TAGS.pop(key, None)
        if not changed:
            raise FileNotFoundError("标签不存在")
        persist_user_state()
    return changed


def persist_trash() -> None:
    with STATE_LOCK:
        write_json_atomic(TRASH_FILE, TRASH_ITEMS)


def is_skipped_directory(name: str) -> bool:
    return name in SKIP_DIRECTORY_NAMES


def display_size(byte_count: int) -> str:
    value = float(byte_count)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


def iso_from_timestamp(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp).astimezone().isoformat(timespec="seconds")


def normalize_prompt_value(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return "\n".join(item.strip() for item in value if item.strip())
    return ""


def extract_prompt(metadata: dict[str, Any]) -> str:
    priority_keys = (
        "prompt",
        "final_prompt",
        "image_prompt",
        "generation_prompt",
        "prompt_text",
        "original_prompt",
        "prompt_summary",
        "description",
    )
    lowered = {str(key).lower(): value for key, value in metadata.items()}
    for key in priority_keys:
        prompt = normalize_prompt_value(lowered.get(key))
        if prompt:
            return prompt

    candidates: list[str] = []

    def walk(value: Any, depth: int = 0) -> None:
        if depth > 4:
            return
        if isinstance(value, dict):
            for key, child in value.items():
                if "prompt" in str(key).lower():
                    prompt = normalize_prompt_value(child)
                    if prompt:
                        candidates.append(prompt)
                walk(child, depth + 1)
        elif isinstance(value, list):
            for child in value[:30]:
                walk(child, depth + 1)

    walk(metadata)
    return max(candidates, key=len) if candidates else ""


def metadata_candidates(image_path: Path) -> list[Path]:
    candidates = [Path(str(image_path) + ".json"), image_path.with_suffix(".json")]
    unique: list[Path] = []
    for candidate in candidates:
        if candidate not in unique:
            unique.append(candidate)
    return unique


def read_image_metadata(image_path: Path) -> tuple[dict[str, Any], Path | None]:
    for candidate in metadata_candidates(image_path):
        value = load_json(candidate, None)
        if isinstance(value, dict):
            return value, candidate
    return {}, None


def record_from_path(image_path: Path, root_config: dict[str, str]) -> dict[str, Any] | None:
    root_path = Path(root_config["path"])
    try:
        stat = image_path.stat()
        relative = image_path.relative_to(root_path).as_posix()
    except (OSError, ValueError):
        return None

    record_key = f"{root_config['id']}::{relative}"
    relative_path = Path(relative)
    parent = relative_path.parent
    folder_segments = [] if parent == Path(".") else list(parent.parts)
    folder_path = "/".join(folder_segments)
    category = folder_segments[0] if folder_segments else "未分类"
    collection = folder_segments[-1] if folder_segments else "根目录"
    metadata, sidecar = read_image_metadata(image_path)
    prompt = extract_prompt(metadata)
    created_at = metadata.get("created_at") or metadata.get("createdAt")
    if not isinstance(created_at, str) or not created_at.strip():
        created_at = iso_from_timestamp(stat.st_mtime)

    metadata_category = metadata.get("category")
    metadata_collection = metadata.get("collection")
    return {
        "id": hashlib.sha1(record_key.encode("utf-8")).hexdigest()[:16],
        "key": record_key,
        "path": relative,
        "rootId": root_config["id"],
        "rootPath": str(root_path),
        "rootLabel": root_config["label"],
        "name": image_path.name,
        "stem": image_path.stem,
        "category": category,
        "collection": collection,
        "folderPath": folder_path,
        "folderName": collection,
        "folderSegments": folder_segments,
        "metadataCategory": metadata_category if isinstance(metadata_category, str) else "",
        "metadataCollection": metadata_collection if isinstance(metadata_collection, str) else "",
        "extension": image_path.suffix.lower().lstrip("."),
        "bytes": stat.st_size,
        "fileVersion": f"{stat.st_mtime_ns:x}-{stat.st_size:x}",
        "sizeLabel": display_size(stat.st_size),
        "mtime": stat.st_mtime,
        "modifiedAt": iso_from_timestamp(stat.st_mtime),
        "createdAt": created_at,
        "prompt": prompt,
        "hasPrompt": bool(prompt),
        "sidecarPath": sidecar.relative_to(root_path).as_posix() if sidecar else "",
    }


def build_folder_tree(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    roots: list[dict[str, Any]] = []
    root_map: dict[str, dict[str, Any]] = {}
    for root in configured_paths():
        node = {
            "id": root["id"],
            "rootId": root["id"],
            "name": root["label"],
            "path": "",
            "count": 0,
            "directCount": 0,
            "children": {},
        }
        roots.append(node)
        root_map[root["id"]] = node

    for record in records:
        root = root_map.get(record["rootId"])
        if not root:
            continue
        root["count"] += 1
        node = root
        cumulative: list[str] = []
        for segment in record.get("folderSegments", []):
            cumulative.append(segment)
            folder_path = "/".join(cumulative)
            child = node["children"].setdefault(
                segment,
                {
                    "id": f"{record['rootId']}::{folder_path}",
                    "rootId": record["rootId"],
                    "name": segment,
                    "path": folder_path,
                    "count": 0,
                    "directCount": 0,
                    "children": {},
                },
            )
            child["count"] += 1
            node = child
        node["directCount"] += 1

    def serialize(node: dict[str, Any]) -> dict[str, Any]:
        children = sorted(
            node["children"].values(),
            key=lambda item: item["name"].casefold(),
        )
        return {
            key: value
            for key, value in node.items()
            if key != "children"
        } | {"children": [serialize(child) for child in children]}

    return [serialize(root) for root in roots]


def rebuild_scan_aggregates() -> None:
    with INDEX_LOCK:
        records = list(INDEX)
    category_counts: dict[str, int] = {}
    total_bytes = 0
    for record in records:
        category = record["category"]
        category_counts[category] = category_counts.get(category, 0) + 1
        total_bytes += record["bytes"]
    categories = [
        {"name": name, "count": count}
        for name, count in sorted(
            category_counts.items(),
            key=lambda item: (-item[1], item[0]),
        )
    ]
    folders = build_folder_tree(records)
    with INDEX_LOCK:
        SCAN_INFO.update(
            {
                "total": len(records),
                "totalBytes": total_bytes,
                "totalSizeLabel": display_size(total_bytes),
                "categories": categories,
                "folders": folders,
            }
        )


def scan_library() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    seen_absolute_paths: set[str] = set()
    for root_config in configured_paths():
        root_path = Path(root_config["path"])
        if not root_path.is_dir() or root_path in {STATE_DIR, APP_DIR}:
            continue
        for base, directory_names, filenames in os.walk(root_path, followlinks=False):
            directory_names[:] = [
                name for name in directory_names if not is_skipped_directory(name)
            ]
            base_path = Path(base)
            for filename in filenames:
                if filename.startswith("."):
                    continue
                image_path = base_path / filename
                if image_path.suffix.lower() not in IMAGE_EXTENSIONS:
                    continue
                absolute_key = str(image_path.resolve(strict=False))
                if absolute_key in seen_absolute_paths:
                    continue
                record = record_from_path(image_path, root_config)
                if record:
                    seen_absolute_paths.add(absolute_key)
                    records.append(record)

    records.sort(key=lambda item: item["mtime"], reverse=True)
    scanned_at = datetime.now().astimezone().isoformat(timespec="seconds")
    with INDEX_LOCK:
        INDEX[:] = records
        INDEX_BY_KEY.clear()
        INDEX_BY_KEY.update({record["key"]: record for record in records})
        SCAN_INFO["scannedAt"] = scanned_at
    rebuild_scan_aggregates()
    migrate_legacy_favorites(records)
    with INDEX_LOCK:
        return dict(SCAN_INFO)


def migrate_legacy_favorites(records: list[dict[str, Any]]) -> None:
    with STATE_LOCK:
        legacy = [item for item in FAVORITES if "::" not in item]
        if not legacy:
            return
        default_id = DEFAULT_PATH_ID
        changed = False
        for old_path in legacy:
            match = next(
                (
                    record
                    for record in records
                    if record["rootId"] == default_id and record["path"] == old_path
                ),
                None,
            )
            if match:
                FAVORITES.discard(old_path)
                FAVORITES.add(match["key"])
                changed = True
        if changed:
            persist_favorites()


def summarize_record(record: dict[str, Any]) -> dict[str, Any]:
    prompt = record.get("prompt", "")
    with STATE_LOCK:
        favorite = record["key"] in FAVORITES
        tags = list(CUSTOM_TAGS.get(record["key"], []))
    return {
        key: record[key]
        for key in (
            "id",
            "key",
            "path",
            "rootId",
            "rootLabel",
            "name",
            "stem",
            "category",
            "collection",
            "folderPath",
            "folderName",
            "extension",
            "bytes",
            "fileVersion",
            "sizeLabel",
            "modifiedAt",
            "createdAt",
            "hasPrompt",
        )
    } | {
        "favorite": favorite,
        "tags": tags,
        "promptExcerpt": prompt[:180] + ("..." if len(prompt) > 180 else ""),
    }


def detailed_record(record: dict[str, Any]) -> dict[str, Any]:
    result = summarize_record(record)
    result.update(
        {
            "prompt": record.get("prompt", ""),
            "sidecarPath": record.get("sidecarPath", ""),
            "metadataCategory": record.get("metadataCategory", ""),
            "metadataCollection": record.get("metadataCollection", ""),
            "rootPath": record.get("rootPath", ""),
            "absolutePath": str(absolute_for_record(record)),
        }
    )
    return result


def record_for_key(key: str) -> dict[str, Any] | None:
    with INDEX_LOCK:
        record = INDEX_BY_KEY.get(key)
        if record:
            return record
        matches = [item for item in INDEX if item["path"] == key]
        if len(matches) == 1:
            return matches[0]
        default_matches = [item for item in matches if item["rootId"] == DEFAULT_PATH_ID]
        return default_matches[0] if default_matches else None


def absolute_for_record(record: dict[str, Any]) -> Path:
    # 不解析最终符号链接。这样删除扫描目录中的符号链接时，只移动链接本身，
    # 不会意外移动链接指向的原文件。
    return Path(record["rootPath"]) / record["path"]


def query_images(params: dict[str, list[str]]) -> dict[str, Any]:
    query = params.get("q", [""])[0].strip().casefold()
    category = params.get("category", [""])[0].strip()
    root_id = params.get("rootId", [""])[0].strip()
    folder = params.get("folder", [""])[0].strip().strip("/")
    favorites_only = params.get("favorite", ["0"])[0] == "1"
    prompt_only = params.get("hasPrompt", ["0"])[0] == "1"
    sort_mode = params.get("sort", ["newest"])[0]
    try:
        offset = max(0, int(params.get("offset", ["0"])[0]))
        limit = min(120, max(1, int(params.get("limit", ["60"])[0])))
    except ValueError:
        offset, limit = 0, 60

    with INDEX_LOCK:
        records = list(INDEX)
        scan_info = dict(SCAN_INFO)
    with STATE_LOCK:
        favorites = set(FAVORITES)
        custom_tags = {key: list(value) for key, value in CUSTOM_TAGS.items()}
        trash_count = len(TRASH_ITEMS)
    available_keys = {record["key"] for record in records}
    available_favorites = favorites & available_keys

    def matches(record: dict[str, Any]) -> bool:
        if category and record["category"] != category:
            return False
        if root_id and record["rootId"] != root_id:
            return False
        if folder:
            record_folder = record.get("folderPath", "")
            if record_folder != folder and not record_folder.startswith(f"{folder}/"):
                return False
        if favorites_only and record["key"] not in favorites:
            return False
        if prompt_only and not record["hasPrompt"]:
            return False
        if query:
            haystack = "\n".join(
                (
                    record["name"],
                    record["path"],
                    record["rootLabel"],
                    record["rootPath"],
                    record["category"],
                    record["collection"],
                    record.get("folderPath", ""),
                    record.get("metadataCategory", ""),
                    record.get("metadataCollection", ""),
                    record.get("prompt", ""),
                    "\n".join(custom_tags.get(record["key"], [])),
                )
            ).casefold()
            return query in haystack
        return True

    filtered = [record for record in records if matches(record)]
    if sort_mode == "oldest":
        filtered.sort(key=lambda item: item["mtime"])
    elif sort_mode == "name":
        filtered.sort(key=lambda item: item["name"].casefold())
    elif sort_mode == "largest":
        filtered.sort(key=lambda item: item["bytes"], reverse=True)
    else:
        filtered.sort(key=lambda item: item["mtime"], reverse=True)

    page = filtered[offset : offset + limit]
    response = {
        "items": [summarize_record(record) for record in page],
        "offset": offset,
        "limit": limit,
        "total": len(filtered),
        "libraryTotal": scan_info.get("total", 0),
        "totalBytes": scan_info.get("totalBytes", 0),
        "totalSizeLabel": scan_info.get("totalSizeLabel", "0 B"),
        "favoriteCount": len(available_favorites),
        "trashCount": trash_count,
        "categories": scan_info.get("categories", []),
        "scannedAt": scan_info.get("scannedAt"),
        "paths": serialize_scan_paths(),
    }
    # 文件夹树可能很大，只随第一页返回；前端后续分页会复用已加载的层级。
    if offset == 0:
        response["folders"] = scan_info.get("folders", [])
    return response


def thumbnail_path(record: dict[str, Any], size: int) -> Path:
    cache_key = hashlib.sha1(
        f"{record['key']}|{record['mtime']}|{size}".encode("utf-8")
    ).hexdigest()
    return THUMB_DIR / f"{cache_key}.webp"


def create_thumbnail(record: dict[str, Any], size: int) -> Path | None:
    if not PIL_AVAILABLE:
        return None
    output = thumbnail_path(record, size)
    if output.exists() and output.stat().st_size > 0:
        return output
    source = absolute_for_record(record)
    if not source.exists():
        return None
    with THUMBNAIL_WORKERS:
        if output.exists() and output.stat().st_size > 0:
            return output
        temporary = output.with_suffix(".tmp")
        try:
            with Image.open(source) as image:
                if getattr(image, "is_animated", False):
                    image.seek(0)
                image = ImageOps.exif_transpose(image)
                image.thumbnail((size, size), Image.Resampling.LANCZOS)
                if image.mode in {"CMYK", "P", "L", "LA"}:
                    image = image.convert("RGBA" if "A" in image.mode else "RGB")
                elif image.mode not in {"RGB", "RGBA"}:
                    image = image.convert("RGB")
                image.save(temporary, format="WEBP", quality=82, method=4)
            temporary.replace(output)
            return output
        except (OSError, ValueError):
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            return None


def trash_entry_by_id(item_id: str) -> dict[str, Any] | None:
    with STATE_LOCK:
        return next((item for item in TRASH_ITEMS if item.get("id") == item_id), None)


def safe_trash_item_root(item_id: str) -> Path:
    if not re.fullmatch(r"\d{10}-[0-9a-f]{10}", str(item_id or "")):
        raise ValueError("无效的回收站记录")
    return TRASH_DIR / item_id


def safe_state_path(relative_path: str) -> Path:
    state_root = STATE_DIR.resolve(strict=False)
    candidate = (state_root / str(relative_path or "")).resolve(strict=False)
    try:
        candidate.relative_to(state_root)
    except ValueError as error:
        raise ValueError("无效的本地状态路径") from error
    return candidate


def move_to_trash(record_key: str, refresh_info: bool = True) -> dict[str, Any]:
    record = record_for_key(record_key)
    if not record:
        raise FileNotFoundError("图片不存在或已被移动")
    source = absolute_for_record(record)
    if not source.exists():
        raise FileNotFoundError("图片文件不存在")

    item_id = f"{int(time.time())}-{uuid.uuid4().hex[:10]}"
    item_root = safe_trash_item_root(item_id)
    image_target = item_root / "files" / record["rootId"] / record["path"]
    image_target.parent.mkdir(parents=True, exist_ok=True)
    moved_sidecars: list[dict[str, str]] = []

    shutil.move(str(source), str(image_target))
    try:
        for sidecar in metadata_candidates(source):
            if not sidecar.exists():
                continue
            sidecar_relative = sidecar.relative_to(Path(record["rootPath"])).as_posix()
            sidecar_target = item_root / "files" / record["rootId"] / sidecar_relative
            sidecar_target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(sidecar), str(sidecar_target))
            moved_sidecars.append(
                {
                    "original": sidecar_relative,
                    "trash": sidecar_target.relative_to(STATE_DIR).as_posix(),
                }
            )
    except OSError:
        source.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(image_target), str(source))
        for moved in moved_sidecars:
            moved_source = safe_state_path(moved["trash"])
            moved_target = Path(record["rootPath"]) / moved["original"]
            if moved_source.exists():
                moved_target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(moved_source), str(moved_target))
        raise

    entry = {
        "id": item_id,
        "originalPath": record["path"],
        "relativePath": record["path"],
        "rootId": record["rootId"],
        "rootPath": record["rootPath"],
        "rootLabel": record["rootLabel"],
        "trashPath": image_target.relative_to(STATE_DIR).as_posix(),
        "sidecars": moved_sidecars,
        "deletedAt": datetime.now().astimezone().isoformat(timespec="seconds"),
        "record": detailed_record(record),
    }
    with STATE_LOCK:
        TRASH_ITEMS.insert(0, entry)
        FAVORITES.discard(record["key"])
        persist_trash()
        persist_favorites()
    with INDEX_LOCK:
        INDEX_BY_KEY.pop(record["key"], None)
        INDEX[:] = [item for item in INDEX if item["key"] != record["key"]]
    if refresh_info:
        rebuild_scan_aggregates()
    return entry


def move_records_to_trash(keys_value: Any) -> dict[str, Any]:
    keys = normalize_record_keys(keys_value)
    deleted: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    for key in keys:
        try:
            entry = move_to_trash(key, refresh_info=False)
            deleted.append({"key": key, "trashId": entry["id"]})
        except (FileNotFoundError, OSError) as error:
            errors.append({"key": key, "error": str(error)})
    if deleted:
        rebuild_scan_aggregates()
    if not deleted and errors:
        raise FileNotFoundError(errors[0]["error"])
    return {
        "deleted": len(deleted),
        "items": deleted,
        "failed": len(errors),
        "errors": errors,
    }


def unique_restore_target(original: Path) -> Path:
    if not original.exists():
        return original
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return original.with_name(f"{original.stem}（已恢复-{stamp}）{original.suffix}")


def restore_from_trash(item_id: str) -> str:
    entry = trash_entry_by_id(item_id)
    if not entry:
        raise FileNotFoundError("回收站记录不存在")
    trash_source = safe_state_path(entry["trashPath"])
    if not trash_source.exists():
        raise FileNotFoundError("回收站中的图片文件不存在")

    original_root = Path(entry.get("rootPath") or default_root_path())
    relative_path = entry.get("relativePath") or entry["originalPath"]
    original = original_root / relative_path
    target = unique_restore_target(original)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(trash_source), str(target))

    for sidecar in entry.get("sidecars", []):
        source = safe_state_path(sidecar["trash"])
        if not source.exists():
            continue
        original_sidecar = original_root / sidecar["original"]
        if target != original:
            if original_sidecar.as_posix() == original.as_posix() + ".json":
                sidecar_target = Path(str(target) + ".json")
            elif original_sidecar == original.with_suffix(".json"):
                sidecar_target = target.with_suffix(".json")
            else:
                sidecar_target = unique_restore_target(original_sidecar)
        else:
            sidecar_target = unique_restore_target(original_sidecar)
        sidecar_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(sidecar_target))

    item_root = safe_trash_item_root(item_id)
    shutil.rmtree(item_root, ignore_errors=True)
    with STATE_LOCK:
        TRASH_ITEMS[:] = [item for item in TRASH_ITEMS if item.get("id") != item_id]
        persist_trash()
    scan_library()
    return str(target)


def permanently_delete_trash(item_id: str) -> None:
    entry = trash_entry_by_id(item_id)
    if not entry:
        raise FileNotFoundError("回收站记录不存在")
    shutil.rmtree(safe_trash_item_root(item_id), ignore_errors=True)
    with STATE_LOCK:
        TRASH_ITEMS[:] = [item for item in TRASH_ITEMS if item.get("id") != item_id]
        persist_trash()


def serialize_trash() -> list[dict[str, Any]]:
    with STATE_LOCK:
        entries = list(TRASH_ITEMS)
    result = []
    for entry in entries:
        record = entry.get("record", {})
        result.append(
            {
                "id": entry.get("id"),
                "name": record.get("name", Path(entry.get("originalPath", "图片")).name),
                "path": entry.get("originalPath", ""),
                "category": record.get("category", "未分类"),
                "rootLabel": entry.get("rootLabel") or record.get("rootLabel", ""),
                "deletedAt": entry.get("deletedAt"),
                "sizeLabel": record.get("sizeLabel", ""),
                "hasPrompt": record.get("hasPrompt", False),
                "promptExcerpt": record.get("promptExcerpt", ""),
            }
        )
    return result


class LocalGalleryServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    allow_network = False


class GalleryHandler(BaseHTTPRequestHandler):
    server_version = f"CodexImageGallery/{APP_VERSION}"

    def log_message(self, format_string: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {format_string % args}")

    def send_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=()",
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'none'; object-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
            "connect-src 'self'",
        )

    def validate_request_host(self) -> bool:
        server = self.server
        if isinstance(server, LocalGalleryServer) and server.allow_network:
            return True
        raw_host = self.headers.get("Host", "")
        try:
            parsed = urllib.parse.urlsplit(f"//{raw_host}")
        except ValueError:
            parsed = None
        if not parsed or not parsed.hostname or not is_loopback_host(parsed.hostname):
            self.send_error_json("拒绝非本机请求", HTTPStatus.FORBIDDEN)
            return False
        return True

    def validate_json_request(self) -> bool:
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().casefold()
        if content_type != "application/json":
            self.send_error_json("接口仅接受 application/json", HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            return False
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = -1
        if content_length <= 0:
            self.send_error_json("请求正文不能为空", HTTPStatus.BAD_REQUEST)
            return False
        if content_length > 1024 * 1024:
            self.send_error_json("请求内容过大", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return False
        fetch_site = self.headers.get("Sec-Fetch-Site", "").casefold()
        if fetch_site == "cross-site":
            self.send_error_json("拒绝跨站请求", HTTPStatus.FORBIDDEN)
            return False
        origin = self.headers.get("Origin")
        if origin:
            try:
                parsed_origin = urllib.parse.urlsplit(origin)
                origin_port = parsed_origin.port or (443 if parsed_origin.scheme == "https" else 80)
                parsed_host = urllib.parse.urlsplit(f"//{self.headers.get('Host', '')}")
            except ValueError:
                parsed_origin = None
                parsed_host = None
                origin_port = -1
            server_port = int(self.server.server_address[1])
            allow_network = (
                isinstance(self.server, LocalGalleryServer) and self.server.allow_network
            )
            allowed_hostname = bool(
                parsed_origin
                and parsed_origin.hostname
                and (
                    (
                        allow_network
                        and parsed_host
                        and parsed_host.hostname
                        and parsed_origin.hostname.casefold() == parsed_host.hostname.casefold()
                    )
                    or (not allow_network and is_loopback_host(parsed_origin.hostname))
                )
            )
            if (
                not parsed_origin
                or parsed_origin.scheme != "http"
                or not parsed_origin.hostname
                or not allowed_hostname
                or origin_port != server_port
            ):
                self.send_error_json("拒绝跨站请求", HTTPStatus.FORBIDDEN)
                return False
        return True

    def send_json(self, value: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_security_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, message: str, status: int = HTTPStatus.BAD_REQUEST) -> None:
        self.send_json({"ok": False, "error": message}, status)

    def read_json_body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("无效的请求长度") from None
        if length <= 0:
            raise ValueError("请求正文不能为空")
        try:
            value = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(value, dict):
                raise ValueError("请求正文必须是 JSON 对象")
            return value
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("请求正文不是有效的 JSON") from None

    def send_file(self, path: Path, content_type: str | None = None, cache: bool = True) -> None:
        try:
            stat = path.stat()
            self.send_response(HTTPStatus.OK)
            self.send_security_headers()
            self.send_header("Content-Type", content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(stat.st_size))
            self.send_header("Cache-Control", "public, max-age=31536000, immutable" if cache else "no-cache")
            self.end_headers()
            with path.open("rb") as handle:
                shutil.copyfileobj(handle, self.wfile)
        except (BrokenPipeError, ConnectionResetError):
            return
        except OSError:
            if not self.wfile.closed:
                self.send_error_json("文件读取失败", HTTPStatus.NOT_FOUND)

    def do_GET(self) -> None:
        if not self.validate_request_host():
            return
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        route = parsed.path

        if route == "/api/images":
            self.send_json(query_images(params))
            return
        if route == "/api/paths":
            self.send_json(
                {
                    "ok": True,
                    "paths": serialize_scan_paths(),
                    "defaultId": DEFAULT_PATH_ID,
                }
            )
            return
        if route == "/api/tags":
            tags = custom_tag_summary()
            self.send_json(
                {
                    "ok": True,
                    "items": tags,
                    "total": len(tags),
                    "taggedImages": custom_tagged_image_count(),
                }
            )
            return
        if route == "/api/image":
            record_key = params.get("key", params.get("path", [""]))[0]
            record = record_for_key(record_key)
            if not record:
                self.send_error_json("图片不存在", HTTPStatus.NOT_FOUND)
                return
            self.send_json({"ok": True, "item": detailed_record(record)})
            return
        if route == "/api/trash":
            self.send_json({"ok": True, "items": serialize_trash()})
            return
        if route == "/api/thumb":
            self.handle_thumbnail(params)
            return
        if route == "/api/media":
            self.handle_media(params)
            return
        if route == "/api/trash/thumb":
            self.handle_trash_media(params, thumbnail=True)
            return
        if route == "/api/trash/media":
            self.handle_trash_media(params, thumbnail=False)
            return
        if route == "/api/config":
            paths = serialize_scan_paths()
            default_path = next((item for item in paths if item["isDefault"]), paths[0] if paths else {})
            self.send_json(
                {
                    "ok": True,
                    "root": default_path.get("path", str(DEFAULT_LIBRARY_ROOT)),
                    "paths": paths,
                    "defaultId": DEFAULT_PATH_ID,
                    "pillow": PIL_AVAILABLE,
                    "app": "Codex 图库",
                    "version": APP_VERSION,
                    "platform": sys.platform,
                    "nativeFolderPicker": sys.platform == "darwin" and bool(shutil.which("osascript")),
                }
            )
            return

        self.serve_static(route)

    def do_POST(self) -> None:
        if not self.validate_request_host() or not self.validate_json_request():
            return
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        try:
            body = self.read_json_body()
            if route == "/api/paths/pick":
                if not shutil.which("osascript"):
                    raise OSError("当前系统不支持原生文件夹选择器")
                result = subprocess.run(
                    [
                        "osascript",
                        "-e",
                        'POSIX path of (choose folder with prompt "选择要扫描的图片目录")',
                    ],
                    capture_output=True,
                    text=True,
                    timeout=180,
                    check=False,
                )
                if result.returncode != 0:
                    self.send_json({"ok": True, "cancelled": True})
                else:
                    self.send_json({"ok": True, "path": result.stdout.strip().rstrip("/")})
                return
            if route == "/api/paths/add":
                entry = add_scan_path(
                    str(body.get("path", "")),
                    str(body.get("label", "")),
                    bool(body.get("makeDefault", False)),
                )
                info = scan_library()
                self.send_json({"ok": True, "item": entry, "scan": info, "paths": serialize_scan_paths()})
                return
            if route == "/api/paths/update":
                entry = update_scan_path(
                    str(body.get("id", "")),
                    str(body.get("path", "")),
                    str(body.get("label", "")),
                    bool(body.get("makeDefault", False)),
                )
                info = scan_library()
                self.send_json({"ok": True, "item": entry, "scan": info, "paths": serialize_scan_paths()})
                return
            if route == "/api/paths/default":
                set_default_scan_path(str(body.get("id", "")))
                info = scan_library()
                self.send_json({"ok": True, "scan": info, "paths": serialize_scan_paths()})
                return
            if route == "/api/paths/delete":
                delete_scan_path(str(body.get("id", "")))
                info = scan_library()
                self.send_json({"ok": True, "scan": info, "paths": serialize_scan_paths()})
                return
            if route == "/api/favorite":
                record_key = str(body.get("key") or body.get("path", ""))
                if not record_for_key(record_key):
                    self.send_error_json("图片不存在", HTTPStatus.NOT_FOUND)
                    return
                with STATE_LOCK:
                    desired = body.get("favorite")
                    if desired is None:
                        desired = record_key not in FAVORITES
                    if desired:
                        FAVORITES.add(record_key)
                    else:
                        FAVORITES.discard(record_key)
                    persist_favorites()
                    result = record_key in FAVORITES
                self.send_json({"ok": True, "favorite": result})
                return
            if route == "/api/tags":
                record_key = str(body.get("key") or body.get("path", ""))
                tags = set_custom_tags(record_key, body.get("tags", []))
                self.send_json({"ok": True, "tags": tags})
                return
            if route == "/api/tags/batch":
                result = add_custom_tags_to_records(body.get("keys"), body.get("tags"))
                self.send_json({"ok": True, **result})
                return
            if route == "/api/tags/rename":
                changed = rename_custom_tag(body.get("oldTag"), body.get("newTag"))
                self.send_json({"ok": True, "changed": changed, "items": custom_tag_summary()})
                return
            if route == "/api/tags/delete":
                changed = delete_custom_tag(body.get("tag"))
                self.send_json({"ok": True, "changed": changed, "items": custom_tag_summary()})
                return
            if route == "/api/rescan":
                info = scan_library()
                self.send_json({"ok": True, "scan": info})
                return
            if route == "/api/delete":
                entry = move_to_trash(str(body.get("key") or body.get("path", "")))
                self.send_json({"ok": True, "trashId": entry["id"]})
                return
            if route == "/api/delete/batch":
                result = move_records_to_trash(body.get("keys"))
                self.send_json({"ok": True, **result})
                return
            if route == "/api/trash/restore":
                restored_path = restore_from_trash(str(body.get("id", "")))
                self.send_json({"ok": True, "path": restored_path})
                return
            if route == "/api/trash/delete":
                permanently_delete_trash(str(body.get("id", "")))
                self.send_json({"ok": True})
                return
            if route == "/api/trash/empty":
                with STATE_LOCK:
                    item_ids = [str(item.get("id")) for item in TRASH_ITEMS]
                for item_id in item_ids:
                    permanently_delete_trash(item_id)
                self.send_json({"ok": True, "deleted": len(item_ids)})
                return
            if route == "/api/reveal":
                record_key = str(body.get("key") or body.get("path", ""))
                record = record_for_key(record_key)
                if not record:
                    self.send_error_json("图片不存在", HTTPStatus.NOT_FOUND)
                    return
                path = absolute_for_record(record)
                if os.name == "nt" and shutil.which("explorer"):
                    subprocess.Popen(["explorer", "/select,", str(path)])
                elif sys.platform == "darwin" and shutil.which("open"):
                    subprocess.Popen(["open", "-R", str(path)])
                elif shutil.which("xdg-open"):
                    subprocess.Popen(["xdg-open", str(path.parent)])
                else:
                    raise OSError("当前系统不支持自动打开文件管理器")
                self.send_json({"ok": True})
                return
            self.send_error_json("接口不存在", HTTPStatus.NOT_FOUND)
        except FileNotFoundError as error:
            self.send_error_json(str(error), HTTPStatus.NOT_FOUND)
        except ValueError as error:
            self.send_error_json(str(error), HTTPStatus.BAD_REQUEST)
        except OSError as error:
            self.send_error_json(f"文件操作失败：{error}", HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_OPTIONS(self) -> None:
        self.send_error_json("不支持跨站预检请求", HTTPStatus.METHOD_NOT_ALLOWED)

    def handle_thumbnail(self, params: dict[str, list[str]]) -> None:
        record_key = params.get("key", params.get("path", [""]))[0]
        record = record_for_key(record_key)
        if not record:
            self.send_error_json("图片不存在", HTTPStatus.NOT_FOUND)
            return
        try:
            size = min(900, max(240, int(params.get("size", ["520"])[0])))
        except ValueError:
            size = 520
        thumbnail = create_thumbnail(record, size)
        if thumbnail:
            self.send_file(thumbnail, "image/webp", cache=True)
        else:
            self.send_file(absolute_for_record(record), cache=True)

    def handle_media(self, params: dict[str, list[str]]) -> None:
        record_key = params.get("key", params.get("path", [""]))[0]
        record = record_for_key(record_key)
        if not record:
            self.send_error_json("图片不存在", HTTPStatus.NOT_FOUND)
            return
        self.send_file(absolute_for_record(record), cache=True)

    def handle_trash_media(self, params: dict[str, list[str]], thumbnail: bool) -> None:
        item_id = params.get("id", [""])[0]
        entry = trash_entry_by_id(item_id)
        if not entry:
            self.send_error_json("回收站记录不存在", HTTPStatus.NOT_FOUND)
            return
        try:
            source = safe_state_path(entry["trashPath"])
        except ValueError as error:
            self.send_error_json(str(error), HTTPStatus.BAD_REQUEST)
            return
        if not source.exists():
            self.send_error_json("回收站文件不存在", HTTPStatus.NOT_FOUND)
            return
        if thumbnail and PIL_AVAILABLE:
            record = dict(entry.get("record", {}))
            record["path"] = entry.get("originalPath", "")
            record["mtime"] = source.stat().st_mtime
            key = hashlib.sha1(f"trash|{item_id}|520".encode("utf-8")).hexdigest()
            output = THUMB_DIR / f"{key}.webp"
            if not output.exists():
                with THUMBNAIL_WORKERS:
                    if not output.exists():
                        temporary = output.with_suffix(".tmp")
                        try:
                            with Image.open(source) as image:
                                if getattr(image, "is_animated", False):
                                    image.seek(0)
                                image = ImageOps.exif_transpose(image)
                                image.thumbnail((520, 520), Image.Resampling.LANCZOS)
                                if image.mode not in {"RGB", "RGBA"}:
                                    image = image.convert("RGBA" if "A" in image.mode else "RGB")
                                image.save(temporary, format="WEBP", quality=82, method=4)
                            temporary.replace(output)
                        except (OSError, ValueError):
                            temporary.unlink(missing_ok=True)
            if output.exists():
                self.send_file(output, "image/webp", cache=True)
                return
        self.send_file(source, cache=True)

    def serve_static(self, route: str) -> None:
        relative = "index.html" if route == "/" else route.lstrip("/")
        requested = (STATIC_DIR / relative).resolve()
        try:
            requested.relative_to(STATIC_DIR.resolve())
        except ValueError:
            self.send_error_json("无效路径", HTTPStatus.BAD_REQUEST)
            return
        if not requested.is_file():
            self.send_error_json("页面不存在", HTTPStatus.NOT_FOUND)
            return
        self.send_file(requested, cache=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex 本地图库")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认仅本机")
    parser.add_argument("--port", type=int, default=4177, help="监听端口")
    parser.add_argument("--open", action="store_true", help="启动后打开浏览器")
    parser.add_argument(
        "--allow-network",
        action="store_true",
        help="明确允许局域网访问；仅在信任的网络中使用",
    )
    args = parser.parse_args()
    if not is_loopback_host(args.host) and not args.allow_network:
        parser.error("非本机监听地址必须同时使用 --allow-network")
    return args


def main() -> None:
    args = parse_args()
    load_persistent_state()
    print(f"正在扫描 {len(configured_paths())} 个目录：")
    for item in configured_paths():
        marker = "（默认）" if item["id"] == DEFAULT_PATH_ID else ""
        print(f"  {item['path']}{marker}")
    scan = scan_library()
    print(
        f"扫描完成：{scan['total']} 张图片，{scan['totalSizeLabel']}，"
        f"{len(scan['categories'])} 个分类"
    )
    server = LocalGalleryServer((args.host, args.port), GalleryHandler)
    server.allow_network = args.allow_network
    url = f"http://{args.host}:{args.port}"
    print(f"Codex 图库已启动：{url}")
    print("按 Control-C 停止服务")
    if args.open:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever(poll_interval=0.4)
    except KeyboardInterrupt:
        print("\n正在停止图库...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
