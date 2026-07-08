import json
import tempfile
import unittest
from pathlib import Path

from app.route_importer import (
    RoutePair,
    collect_delete_targets,
    delete_targets,
    derive_import_identity,
    find_route_pairs,
    format_delete_summary,
    format_pair_summary,
    parse_route_txt,
    write_imported_pair,
)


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


class RouteImportCliTests(unittest.TestCase):
    def test_format_pair_summary_lists_successful_pairs(self):
        pair = RoutePair(Path("root/▌/侧门在上/下路.png"), Path("root/▌/侧门在上/下路.txt"))
        summary = format_pair_summary([pair], Path("root/▌"))

        self.assertIn("成功配对 1 对", summary)
        self.assertIn("▌_侧门在上_下路", summary)
        self.assertIn("图片：", summary)
        self.assertIn("TXT：", summary)


class RouteImportDeleteTests(unittest.TestCase):
    def test_format_delete_summary_lists_files(self):
        summary = format_delete_summary(
            collect_delete_targets(Path("missing"), "none")
        )

        self.assertEqual(summary, "未找到匹配的地图相关文件。")

    def test_collect_delete_targets_matches_map_fragment_and_related_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            project_root = Path(tmp)
            image_path = project_root / "map_images" / "横Y" / "侧门在斜左上" / "斜左下路右路.jpg"
            image_path.parent.mkdir(parents=True)
            image_path.write_bytes(b"image")
            routes_dir = project_root / "routes"
            routes_dir.mkdir()
            route_path = routes_dir / "横Y__侧门在斜左上__斜左下路右路.json"
            route_path.write_text("{}", encoding="utf-8")
            unrelated_route = routes_dir / "┣__侧门在下__左路右路.json"
            unrelated_route.write_text("{}", encoding="utf-8")

            targets = collect_delete_targets(project_root, "横Y")

            self.assertIn(image_path, targets.files)
            self.assertIn(route_path, targets.files)
            self.assertNotIn(unrelated_route, targets.files)

    def test_delete_targets_removes_files_and_empty_map_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            project_root = Path(tmp)
            image_path = project_root / "map_images" / "横Y" / "侧门在斜左上" / "斜左下路右路.jpg"
            image_path.parent.mkdir(parents=True)
            image_path.write_bytes(b"image")
            route_path = project_root / "routes" / "横Y__侧门在斜左上__斜左下路右路.json"
            route_path.parent.mkdir()
            route_path.write_text("{}", encoding="utf-8")

            targets = collect_delete_targets(project_root, "横Y")
            delete_targets(project_root, targets)

            self.assertFalse(image_path.exists())
            self.assertFalse(route_path.exists())
            self.assertFalse((project_root / "map_images" / "横Y").exists())


if __name__ == "__main__":
    unittest.main()
