import base64
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from publish_photo_catalog import collect, make_row, publish, read_catalog, digest, legacy_fingerprint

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

    def test_restore_legacy_review_key_for_already_published_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); dest=root/"v3"; legacy=root/"legacy.json"
            raw=self.raw()
            row={**self.row(),"data":"data:image/jpeg;base64,"+base64.b64encode(raw).decode()}
            legacy.write_text(json.dumps({"photos":[row]}))
            old=make_row(dest,self.row(),raw)
            publish(dest,[old],[])
            result=collect(dest,legacy,500,8,False)
            self.assertEqual(len(result),1)
            self.assertEqual(result[0]["id"],old["id"])
            self.assertEqual(result[0]["legacy_fingerprint"],legacy_fingerprint(row["data"]))
            self.assertEqual(result[0]["legacy_source"],row["source"])

    def test_backfill_preserves_preview_and_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); dest=root/"v3"; legacy=root/"missing.json"
            raw=self.raw()
            old=make_row(dest,self.row(),raw)
            publish(dest,[old],[])
            meta={"query":{"pages":{"1":{"title":"File:Example.jpg","imageinfo":[
                {"url":"https://upload.wikimedia.org/example.jpg","mime":"image/jpeg",
                 "extmetadata":{"Artist":{"value":"Test"},"LicenseShortName":{"value":"CC0 1.0"}}}]}}}}
            with patch("publish_photo_catalog.fetch",side_effect=[json.dumps(meta).encode(),raw]), patch("publish_photo_catalog.time.sleep"):
                result=collect(dest,legacy,500,8,False,True)
            self.assertEqual(len(result),1)
            self.assertEqual(result[0]["id"],old["id"])
            self.assertEqual(result[0]["thumbnail"],old["thumbnail"])
            self.assertEqual(result[0]["original"]["width"],900)
            self.assertEqual(result[0]["original_kind"],"normalized_full")
            self.assertEqual(read_catalog(dest),result)

    def test_online_batch_limit_and_uncovered_word_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); dest=root/"v3"; legacy=root/"missing.json"
            raw=self.raw()
            def result(q):
                return [{"title":"File:"+q+".jpg","imageinfo":[{
                    "url":"https://upload.wikimedia.org/"+q+".jpg",
                    "mime":"image/jpeg","size":len(raw),
                    "extmetadata":{"Artist":{"value":"Test"},"LicenseShortName":{"value":"CC0 1.0"}}}]}]
            with patch("publish_photo_catalog.QUERIES",{"fire":"fire","cat":"cat"}), patch("publish_photo_catalog.seed_search",return_value=[]), patch("publish_photo_catalog.search",side_effect=result) as search_mock, patch("publish_photo_catalog.fetch",return_value=raw), patch("publish_photo_catalog.time.sleep"):
                rows=collect(dest,legacy,500,8,True,max_new=1)
                self.assertEqual(len(rows),1)
                self.assertEqual(rows[0]["word"],"fire")
                search_mock.assert_called_once_with("fire")
                search_mock.reset_mock()
                collect(dest,legacy,500,8,True,max_new=1)
                self.assertEqual(search_mock.call_args_list[0].args,("cat",))

if __name__=="__main__":
    unittest.main()
