import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
from reportlab.pdfgen import canvas

from agents.api import create_app
from agents.document_ai import create_job, normalize_pages, searchable_pdf, spreadsheet, validate_schema
from agents.store import Store


def source_pdf():
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=(300, 200))
    c.rect(10, 10, 100, 100)
    c.showPage()
    c.save()
    return out.getvalue()


def ocr_contract(text="മലയാളം"):
    return {"documents": [{"pages": [{"page_num": 1, "blocks": [
        {"text": "description excluded", "layout_tag": "image", "reading_order": 0},
        {"text": text, "layout_tag": "text", "reading_order": 1, "bbox_norm": [0.1, 0.1, 0.8, 0.2]},
    ]}]}]}


class DocumentAITest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        original = os.environ.copy()
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(original)))
        os.environ["KERALLM_USERS"] = json.dumps({"alice": "a" * 40, "bob": "b" * 40})
        os.environ["RATE_LIMIT_FREE"] = "100"
        for key in ("SARVAM_API_KEY", "REDIS_URL"):
            os.environ.pop(key, None)
        self.a = {"Authorization": "Bearer " + "a" * 40}
        self.b = {"Authorization": "Bearer " + "b" * 40}
        self.db = Store("sqlite:///" + str(Path(self.tmp.name) / "doc.db"))
        self.client = TestClient(create_app(self.db))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def test_owner_bound_jobs_and_missing_key(self):
        base = "/cowork/sarvam/document"
        body = {"file": ("page.pdf", source_pdf(), "application/pdf")}
        self.assertEqual(self.client.post(base, files=body).status_code, 401)
        self.assertEqual(self.client.post(base, files=body, headers=self.a).status_code, 503)
        # This is a real persisted test record, not a fabricated successful provider call.
        local_id = create_job(self.db, "alice", "parse", "test-record", "a" * 64, "application/pdf", "document.pdf")
        self.assertEqual(self.client.get(base, headers=self.b).json(), [])
        listed = self.client.get(base, headers=self.a).json()
        self.assertEqual(listed[0]["id"], local_id)
        self.assertNotIn("upstream", listed[0])
        self.assertNotIn("digest", listed[0])
        for method, path, kwargs in [
            ("GET", "", {}), ("GET", "/xlsx", {}), ("POST", "/pdf", {"files": body}), ("DELETE", "", {})
        ]:
            self.assertEqual(self.client.request(method, base + "/" + local_id + path, headers=self.b,
                                                 **kwargs).status_code, 404)
        self.assertEqual(self.client.get(base + "/" + local_id, headers=self.a).status_code, 503)
        self.assertEqual(self.client.post(base + "/" + local_id + "/pdf", headers=self.a, files=body).status_code, 422)
        self.assertEqual(self.client.delete(base + "/" + local_id, headers=self.a).status_code, 200)
        self.assertEqual(self.client.get(base, headers=self.a).json(), [])

    def test_invalid_input_before_network(self):
        # Placeholder credential exercises local validation only; no upstream requests.
        os.environ["SARVAM_API_KEY"] = "local-validation-only"
        base = "/cowork/sarvam/document"
        pdf = source_pdf()
        for files, data, expected in [
            ({"file": ("bad.html", b"<h1>test</h1>", "text/html")}, {}, 415),
            ({"file": ("bad.pdf", b"not a PDF", "application/pdf")}, {}, 422),
            ({"file": ("bad.png", b"not an image", "image/png")}, {}, 422),
            ({"file": ("good.pdf", pdf, "application/pdf")}, {"operation": "extract", "schema": "{}"}, 422),
            ({"file": ("good.pdf", pdf, "application/pdf")}, {"language": "bad"}, 422),
        ]:
            self.assertEqual(self.client.post(base, files=files, data=data, headers=self.a).status_code, expected)
        self.assertEqual(self.client.post("/cowork/sarvam/transcribe", headers=self.a,
                                         files={"file": ("x.mp3", b"x", "audio/mpeg")},
                                         data={"mode": "invalid"}).status_code, 422)
        self.assertEqual(self.client.post("/cowork/sarvam/speech", headers=self.a,
                                         json={"text": "test", "pace": 99}).status_code, 422)
        self.assertEqual(self.client.post("/cowork/sarvam/speech", headers=self.a,
                                         json={"text": "test", "speaker": "anything"}).status_code, 422)

    def test_schema_and_result_contract(self):
        schema = '{"type":"object","properties":{"name":{"type":"string"}}}'
        self.assertEqual(json.loads(validate_schema(schema)), json.loads(schema))
        with self.assertRaises(HTTPException):
            validate_schema('{"type":"object","properties":{"x":{"type":"string","$ref":"https://a.example"}}}')
        pages = normalize_pages(ocr_contract())
        self.assertEqual(pages[0]["text"], "മലയാളം")
        self.assertEqual(pages[0]["page"], 1)
        with self.assertRaises(HTTPException):
            normalize_pages({"documents": []})

    def test_real_file_exports_no_formula(self):
        table = load_workbook(io.BytesIO(spreadsheet({"name": "കേരളം", "unsafe": "=2+2", "amount": 123})))
        cells = {row[0].value: row[1] for row in table.active.iter_rows(min_row=2)}
        self.assertEqual(cells["name"].value, "കേരളം")
        self.assertEqual(cells["unsafe"].data_type, "s")
        self.assertEqual(cells["amount"].value, 123)
        with self.assertRaises(HTTPException):
            spreadsheet({"oversized": "x" * 32768})
        with self.assertRaises(HTTPException):
            spreadsheet({"invalid": "a\x00b"})
        font = Path("/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf")
        if font.exists():
            text = "മലയാളം"
            os.environ["KERALLM_OCR_FONT"] = str(font)
        else:
            from reportlab import __file__ as reportlab_path
            os.environ["KERALLM_OCR_FONT"] = str(Path(reportlab_path).parent / "fonts" / "Vera.ttf")
            text = "Kerala"
        result = searchable_pdf(source_pdf(), "application/pdf", normalize_pages(ocr_contract(text)))
        self.assertEqual(PdfReader(io.BytesIO(result)).pages[0].extract_text().strip(), text)
        self.assertNotEqual(hashlib.sha256(result).hexdigest(), hashlib.sha256(source_pdf()).hexdigest())
