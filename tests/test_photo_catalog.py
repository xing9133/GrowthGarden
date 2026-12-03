import base64
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from publish_photo_catalog import collect, make_row, publish, read_catalog, digest

class PhotoCatalogTests(unittest.TestCase):
    def raw(self):
        b=io.BytesIO()
        Image.new("RGB",(900,600),(44,90,133)).save(b,"JPEG")
        return b.getvalue()
    def row(self):
        return {"word":"fire","file":"Example.jpg","author":"Test",
            "license":"CC0 1.0",
            "license_url":"https://creativecommons.org/publicdomain/zero/1.0/",
            "source":"https://commons.wikimedia.org/wiki/File:Example.jpg"}
    def test_separate_binary_assets_and_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)
            raw=self.raw()
            row=make_row(dest,self.row(),raw,raw)
            self.assertEqual(row["thumbnail"]["width"],320)
            self.assertEqual(row["original"]["width"],900)
            for field in ("thumbnail","original"):
                a=row[field]
                self.assertEqual(digest((dest/a["path"]).read_bytes()),a["sha256"])
                self.assertNotIn("data:",a["path"])
            publish(dest,[row],[])
            self.assertEqual(read_catalog(dest),[row])
            self.assertNotIn("base64",(dest/"catalog.json").read_text())
    def test_legacy_migration_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            legacy=root/"legacy.json"
            dest=root/"v3"
            row={**self.row(),"data":"data:image/jpeg;base64,"+base64.b64encode(self.raw()).decode()}
            legacy.write_text(json.dumps({"photos":[row,row]}))
            rows=collect(dest,legacy,500,8,False)
            self.assertEqual(len(rows),1)
            self.assertIsNone(rows[0]["original"])
            self.assertEqual(rows[0]["original_kind"],"legacy_preview_only")
            self.assertEqual(collect(dest,legacy,500,8,False),rows)
            self.assertEqual(read_catalog(dest),rows)
    def test_reject_unknown_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                make_row(Path(tmp),{**self.row(),"license":"unknown"},self.raw())

if __name__=="__main__":
    unittest.main()
