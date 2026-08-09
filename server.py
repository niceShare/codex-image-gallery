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
import warnings
import webbrowser
import zipfile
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

PIL_IMAGE_ERRORS: tuple[type[BaseException], ...] = (OSError, ValueError, TypeError)
if PIL_AVAILABLE:
    PIL_IMAGE_ERRORS += (Image.DecompressionBombError, Image.DecompressionBombWarning)

try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
    HEIF_AVAILABLE = True
except (ImportError, OSError, RuntimeError):
    HEIF_AVAILABLE = False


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
ANALYSIS_FILE = STATE_DIR / "analysis.json"
APP_VERSION = "1.4.3"

IMAGE_EXTENSIONS = {
    ".avif",
    ".bmp",
    ".gif",
    ".heic",
    ".heif",
    ".ico",
    ".jpe",
    ".jfif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".tif",
    ".tiff",
    ".webp",
}
IMAGE_CONTENT_TYPES = {
    ".avif": "image/avif",
    ".bmp": "image/bmp",
    ".gif": "image/gif",
    ".heic": "image/heic",
    ".heif": "image/heif",
    ".ico": "image/vnd.microsoft.icon",
    ".jpe": "image/jpeg",
    ".jfif": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".webp": "image/webp",
}
SKIP_DIRECTORY_NAMES = {
    ".codex-image-library",
    ".codex-image-gallery",
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
}
MAX_JSON_BYTES = 6 * 1024 * 1024
MAX_STATE_JSON_BYTES = 256 * 1024 * 1024
MAX_BATCH_ITEMS = 1000
MAX_SCAN_WARNINGS_PER_PATH = 20
THUMBNAIL_WORKERS = threading.BoundedSemaphore(3)

FACET_DEFINITIONS = (
    ("time", "时间"),
    ("role", "角色"),
    ("scene", "场景"),
    ("prop", "道具"),
    ("style", "风格"),
    ("type", "类别"),
    ("tone", "色调"),
    ("orientation", "画幅"),
    ("resolution", "清晰度"),
    ("project", "项目"),
    ("source", "来源"),
    ("format", "格式"),
)
FACET_VALUE_LIMITS = {
    "time": 72,
    "project": 100,
    "source": 40,
    "format": 20,
}
SEMANTIC_RULES: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
    "role": (
        ("女性", ("女孩", "女生", "女性", "女人", "少女", "女主", "woman", "girl", "female")),
        ("男性", ("男孩", "男生", "男性", "男人", "少年", "男主", "man", "boy", "male")),
        ("儿童", ("儿童", "孩子", "小孩", "宝宝", "婴儿", "child", "kid", "baby")),
        ("老人", ("老人", "老者", "爷爷", "奶奶", "elderly", "old man", "old woman")),
        ("人物", ("人物", "角色", "人像", "肖像", "全身", "半身", "portrait", "character", "person")),
        ("动物", ("动物", "宠物", "animal", "pet")),
        ("猫", ("猫", "小猫", "cat", "kitten")),
        ("狗", ("狗", "小狗", "犬", "dog", "puppy")),
        ("狐狸", ("狐狸", "狐妖", "狐灵", "fox")),
        ("龙", ("龙族", "神龙", "巨龙", "dragon")),
        ("怪物", ("怪物", "妖怪", "魔物", "monster", "creature")),
        ("机器人", ("机器人", "机甲", "机械人", "robot", "android", "mecha")),
    ),
    "scene": (
        ("城市", ("城市", "都市", "城镇", "city", "urban", "downtown")),
        ("街道", ("街道", "街景", "巷子", "street", "alley")),
        ("室内", ("室内", "房间", "客厅", "卧室", "办公室", "indoor", "interior", "room")),
        ("户外", ("户外", "野外", "室外", "outdoor", "exterior")),
        ("森林", ("森林", "树林", "丛林", "forest", "jungle", "woods")),
        ("山地", ("山脉", "山峰", "峡谷", "悬崖", "mountain", "canyon", "cliff")),
        ("海洋", ("海洋", "海边", "沙滩", "湖泊", "ocean", "sea", "beach", "lake")),
        ("天空", ("天空", "云海", "云层", "sky", "cloud")),
        ("沙漠", ("沙漠", "荒漠", "desert")),
        ("雪地", ("雪地", "冰原", "冰川", "snow", "winter", "glacier")),
        ("宫殿", ("宫殿", "神殿", "城堡", "palace", "temple", "castle")),
        ("战场", ("战场", "战争", "battlefield", "battle", "war")),
        ("太空", ("太空", "宇宙", "星球", "space", "galaxy", "planet")),
        ("夜景", ("夜景", "夜晚", "月夜", "night", "midnight")),
        ("日景", ("白天", "日景", "清晨", "黄昏", "daylight", "sunrise", "sunset")),
    ),
    "prop": (
        ("武器", ("武器", "兵器", "weapon")),
        ("剑", ("长剑", "宝剑", "刀剑", "sword", "blade")),
        ("枪械", ("枪械", "手枪", "步枪", "rifle", "pistol", "gun")),
        ("车辆", ("车辆", "汽车", "摩托", "卡车", "vehicle", "car", "motorcycle", "truck")),
        ("飞行器", ("飞船", "飞机", "直升机", "spaceship", "aircraft", "helicopter")),
        ("建筑", ("建筑", "楼房", "房屋", "architecture", "building", "house")),
        ("家具", ("家具", "桌子", "椅子", "沙发", "furniture", "table", "chair", "sofa")),
        ("食物", ("食物", "美食", "甜点", "饮料", "food", "dessert", "drink")),
        ("首饰", ("首饰", "珠宝", "项链", "戒指", "jewelry", "necklace", "ring")),
        ("乐器", ("乐器", "吉他", "钢琴", "instrument", "guitar", "piano")),
        ("书籍", ("书本", "书籍", "书架", "book", "bookshelf")),
        ("数码设备", ("手机", "电脑", "相机", "phone", "computer", "camera")),
    ),
    "style": (
        ("摄影写实", ("写实", "真实摄影", "照片级", "photorealistic", "photography", "realistic")),
        ("3D", ("3d", "三维", "c4d", "blender", "octane", "unreal engine")),
        ("动漫", ("动漫", "二次元", "日漫", "anime", "manga")),
        ("插画", ("插画", "绘本", "illustration", "illustrated")),
        ("水彩", ("水彩", "watercolor")),
        ("油画", ("油画", "oil painting")),
        ("素描", ("素描", "铅笔画", "sketch", "pencil drawing")),
        ("漫画", ("漫画", "条漫", "comic", "cartoon")),
        ("像素", ("像素风", "像素艺术", "pixel art", "pixelated")),
        ("赛博朋克", ("赛博朋克", "霓虹未来", "cyberpunk", "neon future")),
        ("中国风", ("中国风", "国风", "古风", "水墨", "chinese style", "ink wash")),
        ("极简", ("极简", "简约", "minimal", "minimalist")),
        ("复古", ("复古", "怀旧", "retro", "vintage")),
        ("黏土", ("黏土", "粘土", "clay", "claymation")),
        ("电影感", ("电影感", "电影级", "大片感", "cinematic", "film still")),
        ("低多边形", ("低多边形", "low poly", "low-poly")),
        ("扁平设计", ("扁平", "flat design", "vector style")),
    ),
    "type": (
        ("角色图", ("角色设定", "角色卡", "角色信息", "人物设定", "character design", "character sheet")),
        ("场景图", ("场景设定", "场景概念", "环境概念", "scene design", "environment concept")),
        ("视频帧", ("视频帧", "抽帧", "scene_", "frame_", "video_analysis", "storyboard frame")),
        ("分镜", ("分镜", "镜头脚本", "storyboard", "shot list")),
        ("海报", ("海报", "poster")),
        ("封面", ("封面", "cover", "thumbnail")),
        ("壁纸", ("壁纸", "wallpaper")),
        ("信息图", ("信息图", "知识卡片", "长图", "infographic")),
        ("产品图", ("产品图", "商品图", "电商图", "product shot", "product photo")),
        ("图标", ("图标", "icon")),
        ("Logo", ("logo", "标志设计", "品牌标识")),
        ("界面设计", ("ui设计", "界面设计", "网页设计", "dashboard", "web design", "app design")),
        ("截图", ("截图", "截屏", "screenshot", "screen shot")),
        ("表情包", ("表情包", "贴纸", "emoji", "sticker", "meme")),
        ("照片", ("照片", "摄影", "photo", "photograph")),
    ),
    "tone": (
        ("黑白", ("黑白", "单色", "monochrome", "black and white", "grayscale")),
        ("暖色", ("暖色", "金色", "橙色", "warm tone", "golden")),
        ("冷色", ("冷色", "蓝色调", "冰蓝", "cool tone", "blue tone")),
        ("暗色", ("暗色", "低调光", "黑暗", "dark", "low key")),
        ("明亮", ("明亮", "高调光", "通透", "bright", "high key")),
        ("鲜艳", ("鲜艳", "高饱和", "vibrant", "colorful", "saturated")),
        ("柔和", ("柔和", "低饱和", "粉彩", "soft color", "pastel", "muted")),
    ),
}
ASCII_KEYWORD_PATTERNS = {
    keyword.casefold(): re.compile(
        rf"(?<![a-z0-9]){re.escape(keyword.casefold())}(?![a-z0-9])"
    )
    for rules in SEMANTIC_RULES.values()
    for _, keywords in rules
    for keyword in keywords
    if re.fullmatch(r"[a-z0-9][a-z0-9 _-]*", keyword.casefold())
}

INDEX_LOCK = threading.RLock()
STATE_LOCK = threading.RLock()
SCAN_LOCK = threading.Lock()
DEDUPE_LOCK = threading.Lock()
EXPORT_LOCK = threading.Lock()
VIDEO_FRAME_CLEANUP_LOCK = threading.Lock()
INDEX: list[dict[str, Any]] = []
INDEX_BY_KEY: dict[str, dict[str, Any]] = {}
FAVORITES: set[str] = set()
CUSTOM_TAGS: dict[str, list[str]] = {}
IMAGE_ANALYSIS_CACHE: dict[str, dict[str, Any]] = {}
ANALYSIS_CACHE_DIRTY = False
TRASH_ITEMS: list[dict[str, Any]] = []
SCAN_PATHS: list[dict[str, str]] = []
DEFAULT_PATH_ID = ""
CHARACTER_LIBRARY_ROOT = ""
SCAN_INFO: dict[str, Any] = {
    "scannedAt": None,
    "scanning": False,
    "scanError": None,
    "scanWarnings": [],
    "pathScanWarnings": {},
    "total": 0,
    "totalBytes": 0,
    "categories": [],
    "folders": [],
    "facets": [],
}


def ensure_state_dirs() -> None:
    for directory in (STATE_DIR, THUMB_DIR, TRASH_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default: Any, max_bytes: int = MAX_JSON_BYTES) -> Any:
    try:
        if not path.exists() or path.stat().st_size > max_bytes:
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
        path_warnings = {
            str(root_id): list(warnings)
            for root_id, warnings in SCAN_INFO.get("pathScanWarnings", {}).items()
            if isinstance(warnings, list)
        }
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
            "warningCount": len(path_warnings.get(item["id"], [])),
            "warnings": path_warnings.get(item["id"], []),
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


WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{number}" for number in range(1, 10)),
    *(f"LPT{number}" for number in range(1, 10)),
}


def normalized_character_library_root(value: Any) -> Path:
    cleaned = str(value or "").strip()
    if not cleaned:
        raise ValueError("请选择角色库根目录")
    root = Path(cleaned).expanduser().resolve(strict=False)
    if not root.exists():
        raise FileNotFoundError("角色库根目录不存在")
    if not root.is_dir():
        raise ValueError("角色库路径不是文件夹")
    return root


def normalize_character_name(value: Any) -> str:
    name = re.sub(r"\s+", " ", str(value or "").strip())
    if not name:
        raise ValueError("请输入角色名称")
    if len(name) > 80:
        raise ValueError("角色名称最多 80 个字符")
    if name in {".", ".."} or name.startswith("."):
        raise ValueError("角色名称不能是隐藏目录")
    if name.endswith((" ", ".")):
        raise ValueError("角色名称不能以空格或句点结尾")
    if re.search(r'[<>:"/\\|?*\x00-\x1f]', name):
        raise ValueError("角色名称不能包含路径分隔符或系统保留字符")
    if name.partition(".")[0].upper() in WINDOWS_RESERVED_NAMES:
        raise ValueError("角色名称不能使用系统保留名")
    return name


def set_character_library_root(value: Any) -> dict[str, Any]:
    global CHARACTER_LIBRARY_ROOT
    root = normalized_character_library_root(value)
    with STATE_LOCK:
        CHARACTER_LIBRARY_ROOT = str(root)
        persist_user_state()
    return serialize_character_library()


def serialize_character_library() -> dict[str, Any]:
    with STATE_LOCK:
        root_value = CHARACTER_LIBRARY_ROOT
    if not root_value:
        return {"configured": False, "root": "", "exists": False, "items": [], "total": 0}

    root = Path(root_value)
    if not root.is_dir():
        return {"configured": True, "root": str(root), "exists": False, "items": [], "total": 0}

    items: list[dict[str, Any]] = []
    try:
        directories = sorted(root.iterdir(), key=lambda path: path.name.casefold())
    except OSError:
        directories = []
    for directory in directories:
        if directory.is_symlink() or not directory.is_dir() or directory.name.startswith("."):
            continue
        try:
            image_count = sum(
                1
                for path in directory.iterdir()
                if path.is_file() and path.suffix.casefold() in IMAGE_EXTENSIONS
            )
        except OSError:
            image_count = 0
        items.append({"name": directory.name, "imageCount": image_count})
    return {
        "configured": True,
        "root": str(root),
        "exists": True,
        "items": items,
        "total": len(items),
    }


def character_directory(name_value: Any) -> tuple[str, Path, bool]:
    name = normalize_character_name(name_value)
    with STATE_LOCK:
        root_value = CHARACTER_LIBRARY_ROOT
    if not root_value:
        raise ValueError("请先配置角色库根目录")
    root = normalized_character_library_root(root_value)
    try:
        entries = list(root.iterdir())
    except OSError as error:
        raise OSError(f"无法读取角色库：{error}") from error
    for entry in entries:
        if entry.name.casefold() != name.casefold():
            continue
        if entry.is_symlink() or not entry.is_dir():
            raise ValueError("同名路径不是可用的角色目录")
        return entry.name, entry, False
    destination = root / name
    destination.mkdir()
    return name, destination, True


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
    global FAVORITES, CUSTOM_TAGS, TRASH_ITEMS, IMAGE_ANALYSIS_CACHE, ANALYSIS_CACHE_DIRTY
    global CHARACTER_LIBRARY_ROOT
    ensure_state_dirs()
    load_scan_path_config()
    state = load_json(STATE_FILE, {"favorites": []}, MAX_STATE_JSON_BYTES)
    trash = load_json(TRASH_FILE, [], MAX_STATE_JSON_BYTES)
    analysis = load_json(ANALYSIS_FILE, {}, MAX_STATE_JSON_BYTES)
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
        raw_character_root = state.get("characterLibraryRoot", "") if isinstance(state, dict) else ""
        CHARACTER_LIBRARY_ROOT = str(raw_character_root).strip()
        TRASH_ITEMS = trash if isinstance(trash, list) else []
        IMAGE_ANALYSIS_CACHE = {
            str(key): value
            for key, value in analysis.items()
            if isinstance(key, str)
            and isinstance(value, dict)
            and isinstance(value.get("version"), str)
            and isinstance(value.get("width"), int)
            and isinstance(value.get("height"), int)
        } if isinstance(analysis, dict) else {}
        ANALYSIS_CACHE_DIRTY = False


def persist_user_state() -> None:
    with STATE_LOCK:
        write_json_atomic(
            STATE_FILE,
            {
                "favorites": sorted(FAVORITES),
                "tags": {key: value for key, value in sorted(CUSTOM_TAGS.items())},
                "characterLibraryRoot": CHARACTER_LIBRARY_ROOT,
            },
        )


def persist_favorites() -> None:
    persist_user_state()


def image_dimensions(record_key: str, file_version: str, image_path: Path) -> tuple[int, int]:
    global ANALYSIS_CACHE_DIRTY
    with STATE_LOCK:
        cached = IMAGE_ANALYSIS_CACHE.get(record_key)
        if cached and cached.get("version") == file_version:
            return int(cached.get("width", 0)), int(cached.get("height", 0))
    width = height = 0
    if PIL_AVAILABLE:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", Image.DecompressionBombWarning)
                with Image.open(image_path) as image:
                    width, height = (int(value) for value in image.size)
        except PIL_IMAGE_ERRORS:
            width = height = 0
    with STATE_LOCK:
        IMAGE_ANALYSIS_CACHE[record_key] = {
            "version": file_version,
            "width": width,
            "height": height,
        }
        ANALYSIS_CACHE_DIRTY = True
    return width, height


def persist_analysis_cache(valid_keys: set[str]) -> None:
    global ANALYSIS_CACHE_DIRTY
    with STATE_LOCK:
        stale_keys = set(IMAGE_ANALYSIS_CACHE) - valid_keys
        if stale_keys:
            for key in stale_keys:
                IMAGE_ANALYSIS_CACHE.pop(key, None)
            ANALYSIS_CACHE_DIRTY = True
        if not ANALYSIS_CACHE_DIRTY:
            return
        write_json_atomic(ANALYSIS_FILE, IMAGE_ANALYSIS_CACHE)
        ANALYSIS_CACHE_DIRTY = False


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


def scan_warning_message(root_path: Path, error: OSError) -> str:
    location = "."
    filename = getattr(error, "filename", None)
    if filename:
        try:
            candidate = Path(os.fsdecode(filename))
            try:
                relative = candidate.relative_to(root_path)
                location = relative.as_posix() or "."
            except ValueError:
                location = candidate.name or "."
        except (TypeError, ValueError):
            pass
    detail = getattr(error, "strerror", None) or str(error) or error.__class__.__name__
    return f"{location}：{detail}"


def append_scan_warning(warnings: list[str], message: str) -> None:
    if message in warnings:
        return
    if len(warnings) < MAX_SCAN_WARNINGS_PER_PATH:
        warnings.append(message)
    elif len(warnings) == MAX_SCAN_WARNINGS_PER_PATH:
        warnings.append("还有更多目录或文件无法读取")


def should_skip_scan_directory(path: Path) -> bool:
    if is_skipped_directory(path.name):
        return True
    try:
        return path.resolve(strict=False) == STATE_DIR
    except (OSError, RuntimeError):
        return False


def scan_directory_identity(path: Path) -> str:
    """Return a cross-platform identity without relying on filesystem inode support."""
    resolved = path.resolve(strict=False)
    return os.path.normcase(os.path.normpath(str(resolved)))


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


def keyword_matches(text: str, keyword: str) -> bool:
    normalized = keyword.casefold()
    if normalized.endswith(("_", "-")):
        return re.search(rf"(?<![a-z0-9]){re.escape(normalized)}", text) is not None
    if pattern := ASCII_KEYWORD_PATTERNS.get(normalized):
        return pattern.search(text) is not None
    return normalized in text


def metadata_dimension_values(metadata: dict[str, Any], keys: tuple[str, ...]) -> list[str]:
    lowered = {str(key).casefold(): value for key, value in metadata.items()}
    values: list[str] = []
    for key in keys:
        raw = lowered.get(key.casefold())
        if isinstance(raw, str):
            candidates = re.split(r"[,，;；/|\n]+", raw)
        elif isinstance(raw, list):
            candidates = [str(item) for item in raw if isinstance(item, (str, int, float))]
        else:
            continue
        for candidate in candidates:
            cleaned = re.sub(r"\s+", " ", candidate.strip())[:40]
            if cleaned and cleaned not in values:
                values.append(cleaned)
    return values[:8]


def inferred_project(folder_segments: list[str]) -> str:
    ignored = {
        "codex", "outputs", "output", "work", "images", "image", "assets", "asset",
        "media", "video_analysis", "frames", "frame", "screenshots", "static", "public",
    }
    saw_date = False
    for segment in folder_segments:
        cleaned = segment.strip()
        if re.fullmatch(r"20\d{2}[-_/]\d{2}[-_/]\d{2}", cleaned):
            saw_date = True
            continue
        if cleaned.casefold() in ignored or not cleaned:
            continue
        if saw_date:
            return cleaned[:80]
    candidates = [segment for segment in folder_segments[1:] if segment.casefold() not in ignored]
    return candidates[0][:80] if candidates else ""


def orientation_dimensions(width: int, height: int) -> tuple[list[str], list[str]]:
    if width <= 0 or height <= 0:
        return [], []
    ratio = width / height
    if ratio >= 2.2:
        orientation = "超宽横图"
    elif ratio <= 0.45:
        orientation = "超长竖图"
    elif 0.9 <= ratio <= 1.1:
        orientation = "方图"
    elif ratio > 1:
        orientation = "横图"
    else:
        orientation = "竖图"
    pixels = width * height
    if pixels >= 8_000_000:
        resolution = "超清 8MP+"
    elif pixels >= 2_000_000:
        resolution = "高清 2MP+"
    elif pixels < 500_000:
        resolution = "小图"
    else:
        resolution = "标准清晰度"
    return [orientation], [resolution]


def infer_dimensions(
    *,
    image_path: Path,
    record_key: str,
    file_version: str,
    relative: str,
    folder_segments: list[str],
    stem: str,
    prompt: str,
    metadata: dict[str, Any],
    created_at: str,
    root_label: str,
    extension: str,
) -> tuple[dict[str, list[str]], int, int, str]:
    searchable = "\n".join(
        (
            relative,
            stem,
            prompt,
            str(metadata.get("category", "")),
            str(metadata.get("collection", "")),
            str(metadata.get("tags", "")),
        )
    ).casefold()
    dimensions: dict[str, list[str]] = {identifier: [] for identifier, _ in FACET_DEFINITIONS}
    for identifier, rules in SEMANTIC_RULES.items():
        for label, keywords in rules:
            if any(keyword_matches(searchable, keyword) for keyword in keywords):
                dimensions[identifier].append(label)

    metadata_fields = {
        "role": ("character", "characters", "character_name", "subject", "角色", "人物"),
        "scene": ("scene", "environment", "location", "场景", "地点"),
        "prop": ("prop", "props", "object", "objects", "道具", "物品"),
        "style": ("style", "art_style", "visual_style", "风格"),
        "type": ("type", "image_type", "category", "类别"),
        "tone": ("tone", "color", "palette", "色调", "配色"),
    }
    for identifier, keys in metadata_fields.items():
        for value in metadata_dimension_values(metadata, keys):
            if value not in dimensions[identifier]:
                dimensions[identifier].append(value)

    width, height = image_dimensions(record_key, file_version, image_path)
    dimensions["orientation"], dimensions["resolution"] = orientation_dimensions(width, height)
    timeline_month = created_at[:7] if re.match(r"^20\d{2}-\d{2}", created_at) else ""
    if timeline_month:
        dimensions["time"] = [timeline_month]
    project = inferred_project(folder_segments)
    if project:
        dimensions["project"] = [project]
    source_values = [root_label]
    if folder_segments and folder_segments[0] not in source_values:
        source_values.append(folder_segments[0])
    dimensions["source"] = source_values
    dimensions["format"] = [extension.upper()] if extension else []

    dimensions = {
        identifier: list(dict.fromkeys(value for value in values if value))[:12]
        for identifier, values in dimensions.items()
        if values
    }
    return dimensions, width, height, timeline_month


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
    extension = image_path.suffix.lower().lstrip(".")
    file_version = f"{stat.st_mtime_ns:x}-{stat.st_size:x}"
    dimensions, width, height, timeline_month = infer_dimensions(
        image_path=image_path,
        record_key=record_key,
        file_version=file_version,
        relative=relative,
        folder_segments=folder_segments,
        stem=image_path.stem,
        prompt=prompt,
        metadata=metadata,
        created_at=created_at,
        root_label=root_config["label"],
        extension=extension,
    )
    auto_tags = [
        value
        for identifier in ("role", "scene", "prop", "style", "type", "tone", "orientation")
        for value in dimensions.get(identifier, [])
    ]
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
        "extension": extension,
        "bytes": stat.st_size,
        "fileVersion": file_version,
        "sizeLabel": display_size(stat.st_size),
        "mtime": stat.st_mtime,
        "modifiedAt": iso_from_timestamp(stat.st_mtime),
        "createdAt": created_at,
        "prompt": prompt,
        "hasPrompt": bool(prompt),
        "sidecarPath": sidecar.relative_to(root_path).as_posix() if sidecar else "",
        "width": width,
        "height": height,
        "timelineMonth": timeline_month,
        "dimensions": dimensions,
        "autoTags": list(dict.fromkeys(auto_tags))[:24],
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
    facet_counts: dict[str, dict[str, int]] = {
        identifier: {} for identifier, _ in FACET_DEFINITIONS
    }
    total_bytes = 0
    for record in records:
        category = record["category"]
        category_counts[category] = category_counts.get(category, 0) + 1
        total_bytes += record["bytes"]
        for identifier, values in record.get("dimensions", {}).items():
            counts = facet_counts.get(identifier)
            if counts is None:
                continue
            for value in values:
                counts[value] = counts.get(value, 0) + 1
    categories = [
        {"name": name, "count": count}
        for name, count in sorted(
            category_counts.items(),
            key=lambda item: (-item[1], item[0]),
        )
    ]
    facets = []
    for identifier, label in FACET_DEFINITIONS:
        counts = facet_counts[identifier]
        if identifier == "time":
            values = sorted(counts.items(), key=lambda item: item[0], reverse=True)
        else:
            values = sorted(counts.items(), key=lambda item: (-item[1], item[0].casefold()))
        limit = FACET_VALUE_LIMITS.get(identifier, 60)
        facets.append(
            {
                "id": identifier,
                "label": label,
                "values": [
                    {"value": value, "count": count}
                    for value, count in values[:limit]
                ],
            }
        )
    folders = build_folder_tree(records)
    with INDEX_LOCK:
        SCAN_INFO.update(
            {
                "total": len(records),
                "totalBytes": total_bytes,
                "totalSizeLabel": display_size(total_bytes),
                "categories": categories,
                "folders": folders,
                "facets": facets,
            }
        )


def scan_library() -> dict[str, Any]:
    with SCAN_LOCK:
        with INDEX_LOCK:
            SCAN_INFO["scanning"] = True
            SCAN_INFO["scanError"] = None
            SCAN_INFO["scanWarnings"] = []
            SCAN_INFO["pathScanWarnings"] = {}
        try:
            records: list[dict[str, Any]] = []
            seen_absolute_paths: set[str] = set()
            path_scan_warnings: dict[str, list[str]] = {}
            for root_config in configured_paths():
                root_path = Path(root_config["path"])
                root_warnings: list[str] = []
                path_scan_warnings[root_config["id"]] = root_warnings
                if not root_path.is_dir():
                    append_scan_warning(root_warnings, "扫描根目录不存在或不可读")
                    continue
                if root_path == STATE_DIR:
                    append_scan_warning(root_warnings, "图库状态目录不会作为图片目录扫描")
                    continue
                visited_directories: set[str] = set()
                unsupported_image_formats: dict[str, int] = {}

                def handle_walk_error(error: OSError) -> None:
                    append_scan_warning(root_warnings, scan_warning_message(root_path, error))

                for base, directory_names, filenames in os.walk(
                    root_path,
                    followlinks=True,
                    onerror=handle_walk_error,
                ):
                    base_path = Path(base)
                    try:
                        directory_identity = scan_directory_identity(base_path)
                    except (OSError, RuntimeError) as error:
                        append_scan_warning(
                            root_warnings,
                            f"{base_path.name or '.'}：目录链接无法解析（{error}）",
                        )
                        directory_names[:] = []
                        continue
                    if directory_identity in visited_directories:
                        directory_names[:] = []
                        continue
                    visited_directories.add(directory_identity)
                    directory_names[:] = sorted(
                        [
                            name
                            for name in directory_names
                            if not should_skip_scan_directory(base_path / name)
                        ],
                        key=lambda name: (
                            (base_path / name).is_symlink(),
                            name.casefold(),
                        ),
                    )
                    for filename in filenames:
                        if filename.startswith("."):
                            continue
                        image_path = base_path / filename
                        if image_path.suffix.lower() not in IMAGE_EXTENSIONS:
                            guessed_type = mimetypes.guess_type(filename)[0] or ""
                            if guessed_type.startswith("image/"):
                                extension = image_path.suffix.lower() or "无扩展名"
                                unsupported_image_formats[extension] = (
                                    unsupported_image_formats.get(extension, 0) + 1
                                )
                            continue
                        try:
                            absolute_key = str(image_path.resolve(strict=False))
                        except OSError as error:
                            append_scan_warning(
                                root_warnings,
                                scan_warning_message(root_path, error),
                            )
                            continue
                        if absolute_key in seen_absolute_paths:
                            continue
                        record = record_from_path(image_path, root_config)
                        if record:
                            seen_absolute_paths.add(absolute_key)
                            records.append(record)
                        else:
                            append_scan_warning(
                                root_warnings,
                                f"{image_path.relative_to(root_path).as_posix()}：图片无法读取",
                            )
                if unsupported_image_formats:
                    summary = "、".join(
                        f"{extension.upper().lstrip('.')} {count} 张"
                        for extension, count in sorted(unsupported_image_formats.items())
                    )
                    append_scan_warning(root_warnings, f"暂不支持的图片格式：{summary}")

            records.sort(key=lambda item: item["mtime"], reverse=True)
            scanned_at = datetime.now().astimezone().isoformat(timespec="seconds")
            scan_warnings = [
                f"{root_config['label']}：{warning}"
                for root_config in configured_paths()
                for warning in path_scan_warnings.get(root_config["id"], [])
            ]
            with INDEX_LOCK:
                INDEX[:] = records
                INDEX_BY_KEY.clear()
                INDEX_BY_KEY.update({record["key"]: record for record in records})
                SCAN_INFO["scannedAt"] = scanned_at
                SCAN_INFO["scanWarnings"] = scan_warnings
                SCAN_INFO["pathScanWarnings"] = path_scan_warnings
            rebuild_scan_aggregates()
            migrate_legacy_favorites(records)
            persist_analysis_cache({record["key"] for record in records})
            with INDEX_LOCK:
                return dict(SCAN_INFO)
        except Exception as error:
            with INDEX_LOCK:
                SCAN_INFO["scanError"] = str(error) or error.__class__.__name__
            raise
        finally:
            with INDEX_LOCK:
                SCAN_INFO["scanning"] = False


def start_scan_in_background() -> threading.Thread | None:
    with INDEX_LOCK:
        if SCAN_INFO.get("scanning"):
            return None
        SCAN_INFO["scanning"] = True
        SCAN_INFO["scanError"] = None

    def run() -> None:
        try:
            scan = scan_library()
            print(
                f"扫描完成：{scan['total']} 张图片，{scan['totalSizeLabel']}，"
                f"{len(scan['categories'])} 个分类，"
                f"{len(scan.get('scanWarnings', []))} 条警告"
            )
        except Exception as error:
            print(f"扫描失败：{error}", file=sys.stderr)

    thread = threading.Thread(target=run, name="gallery-scan", daemon=True)
    thread.start()
    return thread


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
            "width",
            "height",
            "timelineMonth",
            "dimensions",
            "autoTags",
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
    facet_filters: dict[str, list[str]] = {}
    valid_facets = {identifier for identifier, _ in FACET_DEFINITIONS}
    for raw_filter in params.get("facet", []):
        identifier, separator, value = raw_filter.partition(":")
        if separator and identifier in valid_facets and value:
            facet_filters.setdefault(identifier, []).append(value)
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
        dimensions = record.get("dimensions", {})
        for identifier, values in facet_filters.items():
            available_values = dimensions.get(identifier, [])
            if not all(value in available_values for value in values):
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
                    "\n".join(record.get("autoTags", [])),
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
        "scanning": scan_info.get("scanning", False),
        "scanError": scan_info.get("scanError"),
        "scanWarningCount": len(scan_info.get("scanWarnings", [])),
        "scanWarnings": scan_info.get("scanWarnings", []),
        "paths": serialize_scan_paths(),
    }
    # 文件夹树可能很大，只随第一页返回；前端后续分页会复用已加载的层级。
    if offset == 0:
        response["folders"] = scan_info.get("folders", [])
        response["facets"] = scan_info.get("facets", [])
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
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", Image.DecompressionBombWarning)
                with Image.open(source) as image:
                    max_pixels = Image.MAX_IMAGE_PIXELS
                    if max_pixels and image.width * image.height > max_pixels:
                        temporary.unlink(missing_ok=True)
                        return None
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
        except PIL_IMAGE_ERRORS:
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


def move_to_trash(
    record_key: str,
    refresh_info: bool = True,
    persist_changes: bool = True,
) -> dict[str, Any]:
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
        if persist_changes:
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
            entry = move_to_trash(key, refresh_info=False, persist_changes=False)
            deleted.append({"key": key, "trashId": entry["id"]})
        except (FileNotFoundError, OSError) as error:
            errors.append({"key": key, "error": str(error)})
    if deleted:
        persist_trash()
        persist_favorites()
        rebuild_scan_aggregates()
    if not deleted and errors:
        raise FileNotFoundError(errors[0]["error"])
    return {
        "deleted": len(deleted),
        "items": deleted,
        "failed": len(errors),
        "errors": errors,
    }


def normalized_destination_directory(value: Any) -> Path:
    cleaned = str(value or "").strip()
    if not cleaned:
        raise ValueError("请选择目标目录")
    destination = Path(cleaned).expanduser().resolve(strict=False)
    if not destination.exists():
        raise FileNotFoundError("目标目录不存在")
    if not destination.is_dir():
        raise ValueError("目标路径不是文件夹")
    return destination


def unique_flat_filename(
    filename: str,
    used_names: set[str],
    destination: Path | None = None,
) -> str:
    safe_name = Path(str(filename or "")).name.strip()
    if not safe_name or safe_name in {".", ".."}:
        safe_name = "image"
    path = Path(safe_name)
    stem = path.stem or "image"
    suffix = path.suffix
    candidate = safe_name
    number = 2
    while (
        candidate.casefold() in used_names
        or (
            destination is not None
            and (
                (destination / candidate).exists()
                or (destination / candidate).is_symlink()
            )
        )
    ):
        candidate = f"{stem}-{number}{suffix}"
        number += 1
    used_names.add(candidate.casefold())
    return candidate


def records_for_export(keys_value: Any) -> tuple[list[dict[str, Any]], int]:
    keys = normalize_record_keys(keys_value)
    records: list[dict[str, Any]] = []
    for key in keys:
        record = record_for_key(key)
        if record:
            records.append(record)
    if not records:
        raise FileNotFoundError("选择的图片已不存在")
    return records, len(keys) - len(records)


def sidecar_target_for(source: Path, image_source: Path, image_target: Path) -> Path:
    if source == Path(str(image_source) + ".json"):
        return Path(str(image_target) + ".json")
    return image_target.with_suffix(".json")


def unique_character_target(record: dict[str, Any], destination: Path, used_names: set[str]) -> Path:
    source = absolute_for_record(record)
    while True:
        target_name = unique_flat_filename(record["name"], used_names, destination)
        target = destination / target_name
        sidecar_targets = [
            sidecar_target_for(sidecar, source, target)
            for sidecar in metadata_candidates(source)
            if sidecar.is_file()
        ]
        if not any(path.exists() or path.is_symlink() for path in sidecar_targets):
            return target


def assign_records_to_character(keys_value: Any, character_value: Any) -> dict[str, Any]:
    records, missing = records_for_export(keys_value)
    copied: list[str] = []
    errors: list[dict[str, str]] = []
    already_present = 0
    copied_sidecars = 0
    used_names: set[str] = set()

    with EXPORT_LOCK:
        character, destination, created = character_directory(character_value)
        for record in records:
            source = absolute_for_record(record)
            if not source.is_file():
                errors.append({"key": record["key"], "error": "图片文件不存在"})
                continue
            try:
                if source.parent.resolve(strict=False) == destination.resolve(strict=False):
                    already_present += 1
                    continue
            except OSError:
                pass

            target = unique_character_target(record, destination, used_names)
            created_paths: list[Path] = []
            record_sidecars = 0
            try:
                shutil.copy2(source, target)
                created_paths.append(target)
                for sidecar in metadata_candidates(source):
                    if not sidecar.is_file():
                        continue
                    sidecar_target = sidecar_target_for(sidecar, source, target)
                    shutil.copy2(sidecar, sidecar_target)
                    created_paths.append(sidecar_target)
                    record_sidecars += 1
                copied.append(target.name)
                copied_sidecars += record_sidecars
            except OSError as error:
                for created_path in reversed(created_paths):
                    try:
                        created_path.unlink(missing_ok=True)
                    except OSError:
                        pass
                errors.append({"key": record["key"], "error": str(error)})

    if not copied and not already_present and errors:
        raise OSError(errors[0]["error"])
    return {
        "character": character,
        "createdCharacter": created,
        "destination": str(destination),
        "copied": len(copied),
        "copiedSidecars": copied_sidecars,
        "alreadyPresent": already_present,
        "failed": len(errors),
        "missing": missing,
        "files": copied,
        "errors": errors[:50],
    }


def copy_records_to_directory(keys_value: Any, destination_value: Any) -> dict[str, Any]:
    records, missing = records_for_export(keys_value)
    destination = normalized_destination_directory(destination_value)
    copied: list[str] = []
    errors: list[dict[str, str]] = []
    used_names: set[str] = set()
    with EXPORT_LOCK:
        for record in records:
            source = absolute_for_record(record)
            if not source.is_file():
                errors.append({"key": record["key"], "error": "图片文件不存在"})
                continue
            target_name = unique_flat_filename(record["name"], used_names, destination)
            target = destination / target_name
            try:
                shutil.copy2(source, target)
                copied.append(target_name)
            except OSError as error:
                errors.append({"key": record["key"], "error": str(error)})
    if not copied and errors:
        raise OSError(errors[0]["error"])
    return {
        "copied": len(copied),
        "failed": len(errors),
        "missing": missing,
        "destination": str(destination),
        "files": copied,
        "errors": errors[:50],
    }


def package_records_as_zip(
    keys_value: Any,
    destination_value: Any,
    archive_name_value: Any = "",
) -> dict[str, Any]:
    records, missing = records_for_export(keys_value)
    destination = normalized_destination_directory(destination_value)
    requested_name = Path(str(archive_name_value or "").strip()).name
    if not requested_name:
        requested_name = f"Codex图片-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
    elif not requested_name.casefold().endswith(".zip"):
        requested_name += ".zip"

    available: list[tuple[dict[str, Any], Path]] = []
    errors: list[dict[str, str]] = []
    for record in records:
        source = absolute_for_record(record)
        if source.is_file():
            available.append((record, source))
        else:
            errors.append({"key": record["key"], "error": "图片文件不存在"})
    if not available:
        raise FileNotFoundError("选择的图片文件已不存在")

    with EXPORT_LOCK:
        archive_name = unique_flat_filename(requested_name, set(), destination)
        archive_path = destination / archive_name
        temporary = destination / f".{archive_name}.{uuid.uuid4().hex}.tmp"
        entry_names: set[str] = set()
        try:
            with zipfile.ZipFile(
                temporary,
                mode="w",
                # PNG/JPEG/WEBP 等图片本身已经压缩。再次 Deflate 会让大批量
                # 打包长时间占用 CPU，却几乎不会缩小体积；这里只做快速归档。
                compression=zipfile.ZIP_STORED,
                allowZip64=True,
            ) as archive:
                for record, source in available:
                    entry_name = unique_flat_filename(record["name"], entry_names)
                    archive.write(source, arcname=entry_name)
            temporary.replace(archive_path)
        except (OSError, zipfile.BadZipFile):
            temporary.unlink(missing_ok=True)
            raise

    return {
        "packaged": len(available),
        "failed": len(errors),
        "missing": missing,
        "destination": str(destination),
        "archiveName": archive_name,
        "archivePath": str(archive_path),
        "archiveBytes": archive_path.stat().st_size,
        "archiveSizeLabel": display_size(archive_path.stat().st_size),
        "compression": "stored",
        "errors": errors[:50],
    }


def is_codex_video_frame(record: dict[str, Any]) -> bool:
    return "视频帧" in record.get("dimensions", {}).get("type", [])


def clean_codex_video_frames(remove: bool = True) -> dict[str, Any]:
    with VIDEO_FRAME_CLEANUP_LOCK:
        with INDEX_LOCK:
            candidates = [record for record in INDEX if is_codex_video_frame(record)]
        candidate_bytes = sum(record["bytes"] for record in candidates)
        removed: list[dict[str, str]] = []
        errors: list[dict[str, str]] = []
        if remove:
            for record in candidates:
                try:
                    entry = move_to_trash(
                        record["key"],
                        refresh_info=False,
                        persist_changes=False,
                    )
                    removed.append({"key": record["key"], "trashId": entry["id"]})
                    if len(removed) % 1000 == 0:
                        persist_trash()
                        persist_favorites()
                except (FileNotFoundError, OSError) as error:
                    errors.append({"key": record["key"], "error": str(error)})
            if removed:
                persist_trash()
                persist_favorites()
                rebuild_scan_aggregates()
        return {
            "dryRun": not remove,
            "candidates": len(candidates),
            "candidateBytes": candidate_bytes,
            "candidateSizeLabel": display_size(candidate_bytes),
            "removed": len(removed),
            "failed": len(errors),
            "errors": errors[:50],
            "samples": [record["path"] for record in candidates[:12]],
        }


def file_digest(path: Path) -> bytes:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.digest()


def deduplicate_exact(remove: bool = True) -> dict[str, Any]:
    with DEDUPE_LOCK:
        with INDEX_LOCK:
            records = list(INDEX)
        with STATE_LOCK:
            favorites = set(FAVORITES)
            custom_tags = {key: list(tags) for key, tags in CUSTOM_TAGS.items()}

        records_by_size: dict[int, list[dict[str, Any]]] = {}
        for record in records:
            records_by_size.setdefault(record["bytes"], []).append(record)

        records_by_digest: dict[tuple[int, bytes], list[dict[str, Any]]] = {}
        hashed = 0
        unreadable = 0
        for byte_count, candidates in records_by_size.items():
            if len(candidates) < 2:
                continue
            for record in candidates:
                try:
                    digest = file_digest(absolute_for_record(record))
                except OSError:
                    unreadable += 1
                    continue
                records_by_digest.setdefault((byte_count, digest), []).append(record)
                hashed += 1

        duplicate_groups = [
            group for group in records_by_digest.values() if len(group) > 1
        ]

        def retention_score(record: dict[str, Any]) -> tuple[Any, ...]:
            return (
                record["key"] in favorites,
                bool(record.get("hasPrompt")),
                bool(custom_tags.get(record["key"])),
                len(custom_tags.get(record["key"], [])),
                record.get("mtime", 0),
                -len(record.get("path", "")),
            )

        duplicate_groups.sort(
            key=lambda group: (len(group) - 1) * group[0]["bytes"],
            reverse=True,
        )
        removals: list[dict[str, Any]] = []
        samples: list[dict[str, Any]] = []
        for group in duplicate_groups:
            ordered = sorted(group, key=retention_score, reverse=True)
            winner, losers = ordered[0], ordered[1:]
            removals.extend(losers)
            if len(samples) < 12:
                samples.append(
                    {
                        "kept": winner["path"],
                        "keptFavorite": winner["key"] in favorites,
                        "keptPrompt": bool(winner.get("hasPrompt")),
                        "removed": [record["path"] for record in losers[:5]],
                        "count": len(losers),
                        "sizeLabel": winner["sizeLabel"],
                    }
                )

        removed: list[dict[str, str]] = []
        errors: list[dict[str, str]] = []
        if remove:
            for record in removals:
                try:
                    entry = move_to_trash(
                        record["key"],
                        refresh_info=False,
                        persist_changes=False,
                    )
                    removed.append({"key": record["key"], "trashId": entry["id"]})
                    if len(removed) % 1000 == 0:
                        persist_trash()
                        persist_favorites()
                except (FileNotFoundError, OSError) as error:
                    errors.append({"key": record["key"], "error": str(error)})
            if removed:
                persist_trash()
                persist_favorites()
                rebuild_scan_aggregates()

        duplicate_bytes = sum(record["bytes"] for record in removals)
        return {
            "dryRun": not remove,
            "groups": len(duplicate_groups),
            "candidatesHashed": hashed,
            "duplicates": len(removals),
            "duplicateBytes": duplicate_bytes,
            "duplicateSizeLabel": display_size(duplicate_bytes),
            "removed": len(removed),
            "failed": len(errors),
            "unreadable": unreadable,
            "errors": errors[:50],
            "samples": samples,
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


def permanently_delete_trash(item_id: str, persist_changes: bool = True) -> None:
    entry = trash_entry_by_id(item_id)
    if not entry:
        raise FileNotFoundError("回收站记录不存在")
    shutil.rmtree(safe_trash_item_root(item_id), ignore_errors=True)
    with STATE_LOCK:
        TRASH_ITEMS[:] = [item for item in TRASH_ITEMS if item.get("id") != item_id]
        if persist_changes:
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


def query_trash(params: dict[str, list[str]]) -> dict[str, Any]:
    try:
        offset = max(0, int(params.get("offset", ["0"])[0]))
        limit = min(120, max(1, int(params.get("limit", ["60"])[0])))
    except ValueError:
        offset, limit = 0, 60
    items = serialize_trash()
    return {
        "ok": True,
        "items": items[offset : offset + limit],
        "offset": offset,
        "limit": limit,
        "total": len(items),
    }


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
            resolved_content_type = (
                content_type
                or IMAGE_CONTENT_TYPES.get(path.suffix.casefold())
                or mimetypes.guess_type(path.name)[0]
                or "application/octet-stream"
            )
            self.send_header("Content-Type", resolved_content_type)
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
        if route == "/api/characters":
            self.send_json({"ok": True, **serialize_character_library()})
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
            self.send_json(query_trash(params))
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
                    "heif": HEIF_AVAILABLE,
                    "app": "Codex 图库",
                    "version": APP_VERSION,
                    "platform": sys.platform,
                    "nativeFolderPicker": sys.platform == "darwin" and bool(shutil.which("osascript")),
                    "characterLibrary": serialize_character_library(),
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
                prompt = {
                    "save": "选择批量保存图片的目标目录",
                    "zip": "选择 ZIP 压缩包的目标目录",
                    "character": "选择角色库根目录",
                }.get(str(body.get("purpose", "")), "选择要扫描的图片目录")
                result = subprocess.run(
                    [
                        "osascript",
                        "-e",
                        f'POSIX path of (choose folder with prompt "{prompt}")',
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
            if route == "/api/characters/config":
                result = set_character_library_root(body.get("root"))
                self.send_json({"ok": True, **result})
                return
            if route == "/api/characters/assign":
                result = assign_records_to_character(body.get("keys"), body.get("character"))
                self.send_json({"ok": True, **result})
                return
            if route == "/api/export/copy":
                result = copy_records_to_directory(body.get("keys"), body.get("destination"))
                self.send_json({"ok": True, **result})
                return
            if route == "/api/export/zip":
                result = package_records_as_zip(
                    body.get("keys"),
                    body.get("destination"),
                    body.get("archiveName"),
                )
                self.send_json({"ok": True, **result})
                return
            if route == "/api/rescan":
                info = scan_library()
                self.send_json({"ok": True, "scan": info})
                return
            if route == "/api/deduplicate":
                result = deduplicate_exact(remove=not bool(body.get("dryRun", False)))
                self.send_json({"ok": True, **result})
                return
            if route == "/api/video-frames/cleanup":
                result = clean_codex_video_frames(remove=not bool(body.get("dryRun", False)))
                self.send_json({"ok": True, **result})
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
                deleted = 0
                failed = 0
                for item_id in item_ids:
                    try:
                        permanently_delete_trash(item_id, persist_changes=False)
                        deleted += 1
                        if deleted % 1000 == 0:
                            persist_trash()
                    except (FileNotFoundError, OSError, ValueError):
                        failed += 1
                if deleted:
                    persist_trash()
                self.send_json({"ok": True, "deleted": deleted, "failed": failed})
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
                            with warnings.catch_warnings():
                                warnings.simplefilter("ignore", Image.DecompressionBombWarning)
                                with Image.open(source) as image:
                                    max_pixels = Image.MAX_IMAGE_PIXELS
                                    if max_pixels and image.width * image.height > max_pixels:
                                        raise Image.DecompressionBombError(
                                            "图片像素超过安全缩略图限制"
                                        )
                                    if getattr(image, "is_animated", False):
                                        image.seek(0)
                                    image = ImageOps.exif_transpose(image)
                                    image.thumbnail((520, 520), Image.Resampling.LANCZOS)
                                    if image.mode not in {"RGB", "RGBA"}:
                                        image = image.convert("RGBA" if "A" in image.mode else "RGB")
                                    image.save(temporary, format="WEBP", quality=82, method=4)
                            temporary.replace(output)
                        except PIL_IMAGE_ERRORS:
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
    server = LocalGalleryServer((args.host, args.port), GalleryHandler)
    server.allow_network = args.allow_network
    url = f"http://{args.host}:{args.port}"
    print(f"Codex 图库已启动：{url}")
    print(f"正在后台扫描 {len(configured_paths())} 个目录：")
    for item in configured_paths():
        marker = "（默认）" if item["id"] == DEFAULT_PATH_ID else ""
        print(f"  {item['path']}{marker}")
    start_scan_in_background()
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
