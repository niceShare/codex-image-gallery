from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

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
        gallery.DEFAULT_LIBRARY_ROOT = self.library

        root_id = gallery.path_id_for(self.library)
        gallery.SCAN_PATHS[:] = [
            {"id": root_id, "path": str(self.library), "label": "测试图库"}
        ]
        gallery.DEFAULT_PATH_ID = root_id
        gallery.INDEX.clear()
        gallery.INDEX_BY_KEY.clear()
        gallery.FAVORITES.clear()
        gallery.CUSTOM_TAGS.clear()
        gallery.TRASH_ITEMS.clear()
        gallery.SCAN_INFO.update(
            {
                "scannedAt": None,
                "total": 0,
                "totalBytes": 0,
                "totalSizeLabel": "0 B",
                "categories": [],
                "folders": [],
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

    def test_rejects_unsafe_state_paths(self) -> None:
        with self.assertRaises(ValueError):
            gallery.safe_state_path("../../outside")
        with self.assertRaises(ValueError):
            gallery.safe_trash_item_root("../outside")


if __name__ == "__main__":
    unittest.main()
