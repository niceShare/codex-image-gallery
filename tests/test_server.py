from __future__ import annotations

import json
import os
import stat
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

import server as gallery


PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\rIDAT\x08\xd7c\xf8\xcf\xc0\xf0\x1f\x00\x05"
    b"\x00\x01\xff\x89\x99=\x1d\x00\x00\x00\x00IEND\xaeB`\x82"
)


class GalleryTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.library = self.base / "library"
        self.state = self.base / "state"
        self.library.mkdir()

        gallery.STATE_DIR = self.state
        gallery.THUMB_DIR = self.state / "thumbs"
        gallery.TRASH_DIR = self.state / "trash"
        gallery.STATE_FILE = self.state / "state.json"
        gallery.TRASH_FILE = self.state / "trash.json"
        gallery.PATHS_FILE = self.state / "paths.json"
        gallery.ANALYSIS_FILE = self.state / "analysis.json"
        gallery.DEFAULT_LIBRARY_ROOT = self.library

        root_id = gallery.path_id_for(self.library)
        gallery.SCAN_PATHS[:] = [
            {"id": root_id, "path": str(self.library), "label": "测试图库"}
        ]
        gallery.DEFAULT_PATH_ID = root_id
        gallery.CHARACTER_LIBRARY_ROOT = ""
        gallery.INDEX.clear()
        gallery.INDEX_BY_KEY.clear()
        gallery.FAVORITES.clear()
        gallery.CUSTOM_TAGS.clear()
        gallery.IMAGE_ANALYSIS_CACHE.clear()
        gallery.ANALYSIS_CACHE_DIRTY = False
        gallery.TRASH_ITEMS.clear()
        gallery.SCAN_INFO.update(
            {
                "scannedAt": None,
                "scanning": False,
                "scanError": None,
                "scanWarnings": [],
                "pathScanWarnings": {},
                "total": 0,
                "totalBytes": 0,
                "totalSizeLabel": "0 B",
                "categories": [],
                "folders": [],
                "facets": [],
            }
        )
        gallery.ensure_state_dirs()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def create_image(self, relative: str, prompt: str = "") -> Path:
        path = self.library / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(PNG_BYTES)
        if prompt:
            sidecar = Path(str(path) + ".json")
            sidecar.write_text(
                json.dumps({"prompt": prompt, "category": "测试"}, ensure_ascii=False),
                encoding="utf-8",
            )
        return path

    def test_scan_extracts_prompt_and_supports_search(self) -> None:
        self.create_image("角色卡/星璃.png", "霓虹城市中的动漫角色卡")
        self.create_image("海报/发布会.png")

        result = gallery.scan_library()
        self.assertEqual(result["total"], 2)

        search = gallery.query_images({"q": ["霓虹"], "limit": ["20"]})
        self.assertEqual(search["total"], 1)
        self.assertTrue(search["items"][0]["hasPrompt"])
        self.assertTrue(search["items"][0]["fileVersion"])

        category = gallery.query_images({"category": ["海报"], "limit": ["20"]})
        self.assertEqual(category["total"], 1)

    def test_background_scan_reports_progress_and_populates_index(self) -> None:
        self.create_image("后台/启动.png")

        thread = gallery.start_scan_in_background()
        self.assertIsNotNone(thread)
        self.assertTrue(gallery.SCAN_INFO["scanning"])
        thread.join(timeout=3)

        self.assertFalse(thread.is_alive())
        self.assertFalse(gallery.SCAN_INFO["scanning"])
        self.assertIsNone(gallery.SCAN_INFO["scanError"])
        self.assertEqual(gallery.SCAN_INFO["total"], 1)

    @unittest.skipUnless(gallery.PIL_AVAILABLE, "未安装 Pillow")
    def test_scan_keeps_images_rejected_by_pillow_size_protection(self) -> None:
        self.create_image("超大图片.png")

        for error_type in (
            gallery.Image.DecompressionBombError,
            gallery.Image.DecompressionBombWarning,
        ):
            with self.subTest(error_type=error_type.__name__):
                gallery.IMAGE_ANALYSIS_CACHE.clear()
                with mock.patch.object(
                    gallery.Image,
                    "open",
                    side_effect=error_type("图片像素超过安全限制"),
                ):
                    result = gallery.scan_library()

                self.assertEqual(result["total"], 1)
                self.assertIsNone(result["scanError"])
                self.assertEqual(gallery.INDEX[0]["width"], 0)
                self.assertEqual(gallery.INDEX[0]["height"], 0)

    @unittest.skipUnless(gallery.PIL_AVAILABLE, "未安装 Pillow")
    def test_thumbnail_skips_pillow_bombs_and_oversized_pixel_counts(self) -> None:
        self.create_image("超大缩略图.png")
        gallery.scan_library()
        record = gallery.INDEX[0]

        for error_type in (
            gallery.Image.DecompressionBombError,
            gallery.Image.DecompressionBombWarning,
        ):
            with self.subTest(error_type=error_type.__name__):
                with mock.patch.object(
                    gallery.Image,
                    "open",
                    side_effect=error_type("图片像素超过安全限制"),
                ):
                    self.assertIsNone(gallery.create_thumbnail(record, 520))

        oversized = mock.MagicMock()
        oversized.width = int(gallery.Image.MAX_IMAGE_PIXELS or 1) + 1
        oversized.height = 1
        image_context = mock.MagicMock()
        image_context.__enter__.return_value = oversized
        with mock.patch.object(gallery.Image, "open", return_value=image_context):
            self.assertIsNone(gallery.create_thumbnail(record, 520))
        oversized.thumbnail.assert_not_called()

    def test_scan_does_not_exclude_directory_named_like_application(self) -> None:
        self.create_image(f"{gallery.APP_DIR.name}/项目成品.png")

        result = gallery.scan_library()

        self.assertEqual(result["total"], 1)
        self.assertEqual(gallery.INDEX[0]["path"], f"{gallery.APP_DIR.name}/项目成品.png")

    def test_scan_works_when_directory_inodes_are_unreliable(self) -> None:
        self.create_image("一级/二级/网盘图片.png")
        original_stat = Path.stat

        def unreliable_directory_stat(path: Path, *args: object, **kwargs: object):
            result = original_stat(path, *args, **kwargs)
            if not stat.S_ISDIR(result.st_mode):
                return result
            values = list(result)
            values[1] = 0
            values[2] = 0
            return os.stat_result(values)

        with mock.patch.object(Path, "stat", unreliable_directory_stat):
            result = gallery.scan_library()

        self.assertEqual(result["total"], 1)
        self.assertEqual(gallery.INDEX[0]["path"], "一级/二级/网盘图片.png")

    @unittest.skipUnless(hasattr(os, "symlink"), "当前平台不支持符号链接")
    def test_scan_follows_directory_symlink_without_recursing_forever(self) -> None:
        external = self.base / "external"
        external.mkdir()
        (external / "链接图片.png").write_bytes(PNG_BYTES)
        link = self.library / "链接目录"
        try:
            link.symlink_to(external, target_is_directory=True)
            (external / "返回图库").symlink_to(self.library, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"无法创建符号链接：{error}")

        result = gallery.scan_library()

        self.assertEqual(result["total"], 1)
        self.assertEqual(gallery.INDEX[0]["path"], "链接目录/链接图片.png")

    def test_scan_supports_additional_image_formats(self) -> None:
        extensions = ("bmp", "heic", "heif", "ico", "jpe", "jfif", "svg", "tif", "tiff")
        for extension in extensions:
            self.create_image(f"更多格式/示例.{extension}")

        result = gallery.scan_library()

        self.assertEqual(result["total"], len(extensions))
        self.assertEqual(
            {record["extension"] for record in gallery.INDEX},
            set(extensions),
        )

    def test_scan_warns_about_recognized_but_unsupported_image_format(self) -> None:
        unsupported = self.library / "设计源文件.psd"
        unsupported.write_bytes(b"not-a-real-psd")

        result = gallery.scan_library()

        self.assertEqual(result["total"], 0)
        self.assertEqual(len(result["scanWarnings"]), 1)
        self.assertIn("PSD 1 张", result["scanWarnings"][0])

    def test_scan_surfaces_walk_permission_errors(self) -> None:
        self.create_image("可读.png")

        def fake_walk(root: Path, *, followlinks: bool, onerror: object):
            self.assertTrue(followlinks)
            assert callable(onerror)
            onerror(PermissionError(13, "Permission denied", str(self.library / "受限目录")))
            yield str(root), [], ["可读.png"]

        with mock.patch.object(gallery.os, "walk", side_effect=fake_walk):
            result = gallery.scan_library()

        self.assertEqual(result["total"], 1)
        self.assertEqual(len(result["scanWarnings"]), 1)
        self.assertIn("受限目录", result["scanWarnings"][0])
        serialized = gallery.serialize_scan_paths()[0]
        self.assertEqual(serialized["warningCount"], 1)
        self.assertIn("受限目录", serialized["warnings"][0])

    def test_scan_builds_multidimensional_tags_and_facets(self) -> None:
        self.create_image(
            "2026-08-01/赛博城/角色/赛博朋克女孩海报.png",
            "夜晚城市里的女孩拿着长剑，电影感 3D 插画，冷色调",
        )

        result = gallery.scan_library()
        record = gallery.INDEX[0]

        self.assertIn("女性", record["dimensions"]["role"])
        self.assertIn("城市", record["dimensions"]["scene"])
        self.assertIn("剑", record["dimensions"]["prop"])
        self.assertIn("赛博朋克", record["dimensions"]["style"])
        self.assertIn("海报", record["dimensions"]["type"])
        self.assertIn("冷色", record["dimensions"]["tone"])
        self.assertEqual(record["dimensions"]["orientation"], ["方图"])
        facet_ids = {item["id"] for item in result["facets"]}
        self.assertTrue({"time", "role", "scene", "style", "orientation"} <= facet_ids)

        filtered = gallery.query_images({"facet": ["style:赛博朋克", "role:女性"]})
        self.assertEqual(filtered["total"], 1)

    def test_exact_deduplication_prefers_favorite_then_prompt(self) -> None:
        favorite = self.create_image("收藏优先/收藏.png")
        duplicate_prompt = self.create_image("收藏优先/有提示词.png", "同一张图")
        duplicate_plain = self.create_image("收藏优先/普通.png")
        prompt_winner = self.create_image("提示优先/有提示词.png", "另一组重复图")
        prompt_winner.write_bytes(PNG_BYTES + b"group-two")
        prompt_loser = self.create_image("提示优先/普通.png")
        prompt_loser.write_bytes(PNG_BYTES + b"group-two")
        gallery.scan_library()
        favorite_record = next(record for record in gallery.INDEX if record["name"] == favorite.name)
        gallery.FAVORITES.add(favorite_record["key"])

        result = gallery.deduplicate_exact(remove=True)

        self.assertEqual(result["groups"], 2)
        self.assertEqual(result["duplicates"], 3)
        self.assertEqual(result["removed"], 3)
        self.assertTrue(favorite.exists())
        self.assertFalse(duplicate_prompt.exists())
        self.assertFalse(duplicate_plain.exists())
        self.assertTrue(prompt_winner.exists())
        self.assertFalse(prompt_loser.exists())
        self.assertEqual(len(gallery.TRASH_ITEMS), 3)
        trash_page = gallery.query_trash({"offset": ["0"], "limit": ["2"]})
        self.assertEqual(trash_page["total"], 3)
        self.assertEqual(len(trash_page["items"]), 2)

    def test_custom_tags_can_be_renamed_and_deleted(self) -> None:
        self.create_image("人物/角色.png")
        gallery.scan_library()
        key = gallery.INDEX[0]["key"]

        tags = gallery.set_custom_tags(key, "角色，收藏；角色")
        self.assertEqual(tags, ["角色", "收藏"])
        self.assertEqual(gallery.rename_custom_tag("角色", "人物"), 1)
        self.assertEqual(gallery.CUSTOM_TAGS[key], ["人物", "收藏"])
        self.assertEqual(gallery.delete_custom_tag("收藏"), 1)
        self.assertEqual(gallery.CUSTOM_TAGS[key], ["人物"])

    def test_folder_tree_and_descendant_filter(self) -> None:
        self.create_image("设计/海报/春季/发布.png")
        self.create_image("设计/海报/冬季/预告.png")
        self.create_image("设计/角色/主角.png")

        result = gallery.scan_library()
        root = result["folders"][0]
        self.assertEqual(root["name"], "测试图库")
        self.assertEqual(root["count"], 3)
        design = next(item for item in root["children"] if item["name"] == "设计")
        poster = next(item for item in design["children"] if item["name"] == "海报")
        self.assertEqual(poster["path"], "设计/海报")
        self.assertEqual(poster["count"], 2)

        filtered = gallery.query_images(
            {
                "rootId": [root["rootId"]],
                "folder": ["设计/海报"],
                "limit": ["20"],
            }
        )
        self.assertEqual(filtered["total"], 2)
        self.assertTrue(
            all(
                item["folderPath"].startswith("设计/海报/")
                for item in filtered["items"]
            )
        )

    def test_batch_tags_preserve_existing_tags(self) -> None:
        self.create_image("人物/甲.png")
        self.create_image("人物/乙.png")
        gallery.scan_library()
        keys = [record["key"] for record in gallery.INDEX]
        gallery.set_custom_tags(keys[0], ["原标签"])

        result = gallery.add_custom_tags_to_records(keys, "收藏，待处理")
        self.assertEqual(result["matched"], 2)
        self.assertEqual(result["updated"], 2)
        self.assertEqual(gallery.CUSTOM_TAGS[keys[0]], ["原标签", "收藏", "待处理"])
        self.assertEqual(gallery.CUSTOM_TAGS[keys[1]], ["收藏", "待处理"])

    def test_batch_delete_moves_all_images_to_trash(self) -> None:
        first = self.create_image("批量/甲.png", "第一张")
        second = self.create_image("批量/乙.png", "第二张")
        gallery.scan_library()
        keys = [record["key"] for record in gallery.INDEX]

        result = gallery.move_records_to_trash(keys)
        self.assertEqual(result["deleted"], 2)
        self.assertEqual(result["failed"], 0)
        self.assertFalse(first.exists())
        self.assertFalse(second.exists())
        self.assertEqual(len(gallery.TRASH_ITEMS), 2)
        self.assertEqual(gallery.SCAN_INFO["total"], 0)
        self.assertEqual(gallery.SCAN_INFO["folders"][0]["count"], 0)

    def test_batch_copy_flattens_names_without_overwriting(self) -> None:
        self.create_image("第一组/同名.png", "不应复制侧车")
        self.create_image("第二组/同名.png")
        gallery.scan_library()
        destination = self.base / "saved"
        destination.mkdir()
        existing = destination / "同名.png"
        existing.write_bytes(b"existing")

        result = gallery.copy_records_to_directory(
            [record["key"] for record in gallery.INDEX],
            destination,
        )

        self.assertEqual(result["copied"], 2)
        self.assertEqual(existing.read_bytes(), b"existing")
        self.assertTrue((destination / "同名-2.png").exists())
        self.assertTrue((destination / "同名-3.png").exists())
        self.assertEqual(list(destination.glob("*.json")), [])

    def test_character_library_creates_character_and_copies_sidecars(self) -> None:
        self.create_image("第一组/同名.png", "角色提示词")
        self.create_image("第二组/同名.png")
        gallery.scan_library()
        character_root = self.base / "characters"
        character_root.mkdir()

        config = gallery.set_character_library_root(character_root)
        result = gallery.assign_records_to_character(
            [record["key"] for record in gallery.INDEX],
            "星璃",
        )

        self.assertTrue(config["configured"])
        self.assertTrue(result["createdCharacter"])
        self.assertEqual(result["copied"], 2)
        self.assertEqual(result["copiedSidecars"], 1)
        character_dir = character_root / "星璃"
        self.assertEqual(
            sorted(path.name for path in character_dir.glob("*.png")),
            ["同名-2.png", "同名.png"],
        )
        sidecars = list(character_dir.glob("*.json"))
        self.assertEqual(len(sidecars), 1)
        self.assertIn("角色提示词", sidecars[0].read_text(encoding="utf-8"))
        self.assertEqual(gallery.serialize_character_library()["items"][0]["imageCount"], 2)
        persisted = json.loads(gallery.STATE_FILE.read_text(encoding="utf-8"))
        self.assertEqual(persisted["characterLibraryRoot"], str(character_root.resolve()))
        gallery.CHARACTER_LIBRARY_ROOT = ""
        gallery.load_persistent_state()
        self.assertEqual(gallery.CHARACTER_LIBRARY_ROOT, str(character_root.resolve()))

        repeated = gallery.assign_records_to_character(
            [gallery.INDEX[0]["key"]],
            "星璃",
        )
        self.assertFalse(repeated["createdCharacter"])
        self.assertEqual(repeated["copied"], 1)
        self.assertEqual(len(list(character_dir.glob("*.png"))), 3)

        character_root_id = gallery.path_id_for(character_root)
        gallery.SCAN_PATHS[:] = [
            {"id": character_root_id, "path": str(character_root), "label": "角色库"}
        ]
        gallery.DEFAULT_PATH_ID = character_root_id
        gallery.scan_library()
        existing = gallery.assign_records_to_character(
            [gallery.INDEX[0]["key"]],
            "星璃",
        )
        self.assertEqual(existing["alreadyPresent"], 1)
        self.assertEqual(existing["copied"], 0)
        self.assertEqual(len(list(character_dir.glob("*.png"))), 3)

    def test_character_library_rejects_unsafe_character_names(self) -> None:
        self.create_image("角色.png")
        gallery.scan_library()
        character_root = self.base / "characters"
        character_root.mkdir()
        gallery.set_character_library_root(character_root)

        for name in ("../越界", ".hidden", "CON", "角色/子目录"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                gallery.assign_records_to_character([gallery.INDEX[0]["key"]], name)

        self.assertEqual(list(character_root.iterdir()), [])

    def test_batch_zip_is_flat_and_renames_duplicate_names(self) -> None:
        self.create_image("第一组/同名.png", "不应打包侧车")
        self.create_image("第二组/同名.png")
        gallery.scan_library()
        destination = self.base / "packages"
        destination.mkdir()

        result = gallery.package_records_as_zip(
            [record["key"] for record in gallery.INDEX],
            destination,
            "精选图片",
        )

        archive_path = Path(result["archivePath"])
        self.assertEqual(archive_path.name, "精选图片.zip")
        with zipfile.ZipFile(archive_path) as archive:
            self.assertEqual(archive.namelist(), ["同名.png", "同名-2.png"])
            self.assertTrue(all("/" not in name for name in archive.namelist()))
            self.assertTrue(all(not name.endswith(".json") for name in archive.namelist()))
            self.assertTrue(
                all(item.compress_type == zipfile.ZIP_STORED for item in archive.infolist())
            )

    def test_codex_video_frame_cleanup_moves_detected_frames_to_trash(self) -> None:
        frame = self.create_image("临时文件/frame_0001.png", "视频内容分析")
        frame_sidecar = Path(str(frame) + ".json")
        regular = self.create_image("成品/海报.png")
        gallery.scan_library()

        preview = gallery.clean_codex_video_frames(remove=False)
        self.assertEqual(preview["candidates"], 1)
        self.assertEqual(preview["removed"], 0)
        self.assertTrue(frame.exists())

        result = gallery.clean_codex_video_frames(remove=True)
        self.assertEqual(result["removed"], 1)
        self.assertFalse(frame.exists())
        self.assertFalse(frame_sidecar.exists())
        self.assertTrue(regular.exists())
        self.assertEqual(len(gallery.TRASH_ITEMS), 1)
        self.assertEqual(gallery.SCAN_INFO["total"], 1)

    def test_delete_moves_image_and_sidecar_to_recoverable_trash(self) -> None:
        image = self.create_image("插画/雨夜.png", "雨夜中的人物")
        sidecar = Path(str(image) + ".json")
        gallery.scan_library()

        entry = gallery.move_to_trash(gallery.INDEX[0]["key"])
        self.assertFalse(image.exists())
        self.assertFalse(sidecar.exists())
        self.assertTrue(gallery.safe_state_path(entry["trashPath"]).exists())

        restored = Path(gallery.restore_from_trash(entry["id"]))
        self.assertTrue(restored.exists())
        self.assertTrue(Path(str(restored) + ".json").exists())
        self.assertEqual(gallery.TRASH_ITEMS, [])

    @unittest.skipUnless(hasattr(os, "symlink"), "当前平台不支持符号链接")
    def test_delete_of_symlink_keeps_target_file(self) -> None:
        target = self.base / "outside.png"
        target.write_bytes(PNG_BYTES)
        link = self.library / "链接.png"
        try:
            link.symlink_to(target)
        except OSError as error:
            self.skipTest(f"无法创建符号链接：{error}")

        gallery.scan_library()
        gallery.move_to_trash(gallery.INDEX[0]["key"])
        self.assertTrue(target.exists())
        self.assertFalse(link.exists())

    def test_http_security_headers_and_post_guards(self) -> None:
        self.create_image("测试.png")
        gallery.scan_library()
        server = gallery.LocalGalleryServer(("127.0.0.1", 0), gallery.GalleryHandler)
        server.allow_network = False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{server.server_port}"
        try:
            with urllib.request.urlopen(f"{base_url}/api/config", timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers["X-Frame-Options"], "DENY")
                self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])

            form_request = urllib.request.Request(
                f"{base_url}/api/trash/empty",
                data=b"submit=1",
                method="POST",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            with self.assertRaises(urllib.error.HTTPError) as form_error:
                urllib.request.urlopen(form_request, timeout=3)
            self.assertEqual(form_error.exception.code, 415)

            cross_site = urllib.request.Request(
                f"{base_url}/api/rescan",
                data=b"{}",
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "Origin": "https://evil.example",
                },
            )
            with self.assertRaises(urllib.error.HTTPError) as origin_error:
                urllib.request.urlopen(cross_site, timeout=3)
            self.assertEqual(origin_error.exception.code, 403)

            valid = urllib.request.Request(
                f"{base_url}/api/rescan",
                data=b"{}",
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(valid, timeout=3) as response:
                self.assertEqual(response.status, 200)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_http_export_and_video_cleanup_routes(self) -> None:
        frame = self.create_image("临时文件/frame_0042.png")
        gallery.scan_library()
        key = gallery.INDEX[0]["key"]
        destination = self.base / "http-output"
        destination.mkdir()
        server = gallery.LocalGalleryServer(("127.0.0.1", 0), gallery.GalleryHandler)
        server.allow_network = False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{server.server_port}"

        def post(route: str, body: dict[str, object]) -> dict[str, object]:
            request = urllib.request.Request(
                f"{base_url}{route}",
                data=json.dumps(body).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=3) as response:
                return json.loads(response.read().decode("utf-8"))

        try:
            copied = post(
                "/api/export/copy",
                {"keys": [key], "destination": str(destination)},
            )
            self.assertEqual(copied["copied"], 1)
            packaged = post(
                "/api/export/zip",
                {"keys": [key], "destination": str(destination)},
            )
            self.assertEqual(packaged["packaged"], 1)
            self.assertTrue(Path(str(packaged["archivePath"])).exists())

            character_root = self.base / "http-characters"
            character_root.mkdir()
            character_config = post(
                "/api/characters/config",
                {"root": str(character_root)},
            )
            self.assertTrue(character_config["configured"])
            assigned = post(
                "/api/characters/assign",
                {"keys": [key], "character": "测试角色"},
            )
            self.assertEqual(assigned["copied"], 1)
            self.assertTrue((character_root / "测试角色" / frame.name).exists())

            preview = post("/api/video-frames/cleanup", {"dryRun": True})
            self.assertEqual(preview["candidates"], 1)
            cleaned = post("/api/video-frames/cleanup", {"dryRun": False})
            self.assertEqual(cleaned["removed"], 1)
            self.assertFalse(frame.exists())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_rejects_unsafe_state_paths(self) -> None:
        with self.assertRaises(ValueError):
            gallery.safe_state_path("../../outside")
        with self.assertRaises(ValueError):
            gallery.safe_trash_item_root("../outside")


if __name__ == "__main__":
    unittest.main()
