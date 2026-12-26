"""Authenticated Sarvam Document AI jobs, bounded local exports, no stored document bodies."""
import hashlib
import io
import json
import math
import os
import re
import time
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from fastapi import Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from agents.cowork import LIMIT, SARVAM, request_json, sarvam_headers

LANGUAGES = frozenset("ml-IN en-IN hi-IN ta-IN kn-IN te-IN bn-IN mr-IN gu-IN pa-IN od-IN as-IN brx-IN doi-IN ks-IN kok-IN mai-IN mni-IN ne-IN sa-IN sat-IN sd-IN ur-IN".split())
TERMINAL = {"completed", "partially_completed", "failed", "rejected"}
UPSTREAM_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
MIMES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def validate_schema(value):
    if not isinstance(value, str) or len(value.encode()) > 16000:
        raise HTTPException(422, "Extraction schema must be at most 16 KiB")
    try:
        schema = json.loads(value)
        count = 0

        def check(node, depth=0):
            nonlocal count
            count += 1
            if depth > 4 or count > 100 or not isinstance(node, dict):
                raise ValueError()
            kind = node.get("type")
            if kind not in ("object", "array", "string", "number", "integer", "boolean"):
                raise ValueError()
            if set(node) - {"type", "properties", "items", "description", "enum", "required", "additionalProperties"}:
                raise ValueError()
            if kind == "object":
                props = node.get("properties")
                if not isinstance(props, dict) or not props or len(props) > 50:
                    raise ValueError()
                for name, child in props.items():
                    if not isinstance(name, str) or not name or len(name) > 80:
                        raise ValueError()
                    check(child, depth + 1)
            if kind == "array":
                check(node.get("items"), depth + 1)

        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ValueError()
        check(schema)
    except (ValueError, TypeError, RecursionError):
        raise HTTPException(422, "Use a bounded JSON object extraction schema with typed properties") from None
    return json.dumps(schema, ensure_ascii=False)


async def document_bytes(file):
    ext = Path(file.filename or "").suffix.lower()
    mime = MIMES.get(ext)
    if not mime or file.content_type not in (mime, "application/octet-stream"):
        raise HTTPException(415, "Choose a PDF, PNG or JPEG document")
    data = await file.read(LIMIT + 1)
    if not data or len(data) > LIMIT:
        raise HTTPException(413, "Document must be nonempty and at most 12 MiB")
    if mime == "application/pdf":
        from pypdf import PdfReader
        try:
            if not data.startswith(b"%PDF-"):
                raise ValueError()
            reader = PdfReader(io.BytesIO(data), strict=True)
            if reader.is_encrypted or not 1 <= len(reader.pages) <= 20:
                raise ValueError()
        except Exception:
            raise HTTPException(422, "Expected a readable, unencrypted PDF of at most 20 pages") from None
    else:
        from PIL import Image
        try:
            with Image.open(io.BytesIO(data)) as image:
                if image.format != ("PNG" if ext == ".png" else "JPEG") or image.width * image.height > 25_000_000:
                    raise ValueError()
                image.verify()
        except Exception:
            raise HTTPException(422, "Expected a valid image of at most 25 megapixels") from None
    return data, mime, "document" + ext


def create_job(db, owner, operation, upstream, digest, mime, name):
    local_id = str(uuid4())
    with db.connection() as c:
        db.run(c, "INSERT INTO document_jobs VALUES (?,?,?,?,?,?,?,?)",
               (local_id, owner, operation, upstream, digest, mime, name, time.time()))
    return local_id


def lookup_job(db, owner, job_id):
    with db.connection() as c:
        row = db.run(c, "SELECT * FROM document_jobs WHERE owner=? AND id=?", (owner, str(job_id))).fetchone()
    if not row:
        raise HTTPException(404, "Document job not found")
    return dict(row)


def normalize_pages(result):
    if not isinstance(result, dict) or not isinstance(result.get("documents"), list):
        raise HTTPException(502, "Document AI returned invalid pages")
    if len(result["documents"]) != 1 or not isinstance(result["documents"][0], dict):
        raise HTTPException(502, "Expected exactly one OCR document")
    source = result["documents"][0].get("pages")
    if not isinstance(source, list) or not source or len(source) > 20:
        raise HTTPException(502, "Document AI returned no usable pages")
    pages, used = [], set()
    size = 0
    for page in source:
        if not isinstance(page, dict):
            raise HTTPException(502, "Document AI returned invalid page")
        number = page.get("page_num")
        if type(number) is not int or not 1 <= number <= 20 or number in used:
            raise HTTPException(502, "Document AI returned invalid page number")
        used.add(number)
        blocks = page.get("blocks")
        if not isinstance(blocks, list) or len(blocks) > 4000:
            raise HTTPException(502, "Document AI returned invalid blocks")
        clean = []
        for block in blocks:
            if not isinstance(block, dict) or not isinstance(block.get("text"), str):
                continue
            if block.get("layout_tag") in ("image", "figure"):
                continue
            value = block["text"].strip()
            if not value:
                continue
            size += len(value)
            if size > 1_000_000:
                raise HTTPException(502, "OCR result exceeds text limit")
            box = block.get("bbox_norm")
            if not (isinstance(box, list) and len(box) == 4 and all(
                    type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1 for x in box)
                    and box[0] < box[2] and box[1] < box[3]):
                box = None
            order = block.get("reading_order")
            clean.append({"text": value, "bbox": box, "order": order if type(order) is int else len(clean)})
        clean.sort(key=lambda x: x["order"])
        pages.append({"page": number, "text": "\n\n".join(b["text"] for b in clean), "blocks": clean})
    return sorted(pages, key=lambda p: p["page"])


def spreadsheet(result):
    """One result object, typed scalar cells; nested data serialized, never formulas."""
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    if not isinstance(result, dict) or not result or len(result) > 100:
        raise HTTPException(502, "No usable structured extraction result")
    book = Workbook()
    sheet = book.active
    sheet.title = "Extracted fields"
    sheet.append(["Field", "Value"])
    def safe_text(value):
        if len(value) > 32767 or ILLEGAL_CHARACTERS_RE.search(value):
            raise HTTPException(422, "Extraction contains a value unsupported by XLSX; use JSON export")
        return value

    for key, value in result.items():
        cell = sheet.cell(sheet.max_row + 1, 1, safe_text(str(key)))
        cell.data_type = "s"
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        if isinstance(value, str):
            cell = sheet.cell(cell.row, 2, safe_text(value))
            cell.data_type = "s"
        else:
            sheet.cell(cell.row, 2, value)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def searchable_pdf(data, mime, pages):
    """Preserve PDF / image appearance; add an invisible, Unicode OCR text layer."""
    from PIL import Image, ImageOps
    from pypdf import PdfReader, PdfWriter
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader

    font = Path(os.getenv("KERALLM_OCR_FONT", "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf"))
    if not font.is_file():
        raise HTTPException(503, "Configure KERALLM_OCR_FONT with a Malayalam Unicode TrueType font")
    try:
        pdfmetrics.registerFont(TTFont("KeraOCR", str(font)))
        if mime != "application/pdf":
            source = io.BytesIO()
            with Image.open(io.BytesIO(data)) as raw:
                image = ImageOps.exif_transpose(raw).convert("RGB")
                w, h = image.size
                c = canvas.Canvas(source, pagesize=(w, h))
                c.drawImage(ImageReader(image), 0, 0, width=w, height=h)
                c.showPage()
                c.save()
            data = source.getvalue()
        reader = PdfReader(io.BytesIO(data), strict=True)
        by_number = {p["page"]: p for p in pages}
        if set(by_number) != set(range(1, len(reader.pages) + 1)):
            raise ValueError("Incomplete OCR page coverage")
        writer = PdfWriter()
        placed = 0
        for number, original in enumerate(reader.pages, 1):
            page = writer.add_page(original, excluded_keys=("/Annots", "/AA"))
            page.transfer_rotation_to_content()
            w, h = float(page.mediabox.width), float(page.mediabox.height)
            if not 0 < w <= 30000 or not 0 < h <= 30000:
                raise ValueError("Invalid page dimensions")
            overlay = io.BytesIO()
            c = canvas.Canvas(overlay, pagesize=(w, h))
            for b in by_number[number]["blocks"]:
                if not b["bbox"]:
                    raise ValueError("Missing OCR coordinates")
                x0, y0, x1, y1 = b["bbox"]
                text = " ".join(b["text"].split())
                # Refuse unsupported glyphs rather than silently replacing them.
                char_widths = pdfmetrics.getFont("KeraOCR").face.charWidths
                if any(ord(ch) not in char_widths for ch in text):
                    raise HTTPException(422, "OCR font lacks characters; configure a font covering the document language")
                scale = pdfmetrics.stringWidth(text, "KeraOCR", 1)
                if not scale:
                    continue
                size = max(0.1, min((y1-y0)*h*0.85, (x1-x0)*w/scale))
                t = c.beginText(x0*w, (1-y1)*h + size*0.15)
                t.setFont("KeraOCR", size)
                t.setTextRenderMode(3)
                t.textOut(text)
                c.drawText(t)
                placed += 1
            c.showPage()
            c.save()
            page.merge_translated_page(PdfReader(overlay).pages[0], float(page.mediabox.left), float(page.mediabox.bottom))
        if not placed:
            raise ValueError("No positioned OCR text")
        out = io.BytesIO()
        writer.write(out)
        if out.tell() > 32 * 1024 * 1024:
            raise ValueError("PDF export too large")
        return out.getvalue()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Cannot create searchable PDF from the supplied source and complete OCR positions") from None


def register_document_ai(app, owner, db):
    @app.post("/cowork/sarvam/document", status_code=201)
    async def submit(file: UploadFile = File(...), operation: Literal["parse", "extract"] = Form("parse"),
                     language: str = Form("ml-IN"), extraction_schema: str = Form("", alias="schema"), user=Depends(owner)):
        headers = sarvam_headers()
        if language not in LANGUAGES:
            raise HTTPException(422, "Unsupported document language")
        fields = {"language": language, "output_format": "json"}
        if operation == "extract":
            fields.update(schema=validate_schema(extraction_schema), mode="basic")
        data, mime, safe_name = await document_bytes(file)
        headers["Idempotency-Key"] = str(uuid4())
        result = await request_json(SARVAM + "/doc-ai/v1/job/" + operation, headers=headers,
                                    files={"file": (safe_name, data, mime)}, data=fields)
        upstream = result.get("job_id") if isinstance(result, dict) else None
        if not isinstance(upstream, str) or not UPSTREAM_ID.fullmatch(upstream):
            raise HTTPException(502, "Document AI returned invalid job ID")
        job = await run_in_threadpool(create_job, db, user, operation, upstream, hashlib.sha256(data).hexdigest(), mime, safe_name)
        return {"id": job, "operation": operation, "status": "submitted"}

    @app.get("/cowork/sarvam/document")
    def jobs(user=Depends(owner)):
        with db.connection() as c:
            return [dict(r) for r in db.run(c, "SELECT id,operation,name,created FROM document_jobs WHERE owner=? ORDER BY created DESC LIMIT 50", (user,))]

    async def status(job):
        result = await request_json(SARVAM + "/doc-ai/v1/job/" + job["upstream"] + "/status",
                                    method="GET", headers=sarvam_headers())
        state = result.get("status") if isinstance(result, dict) else None
        if state not in TERMINAL | {"pending", "running", "processing", "queued", "in_progress"}:
            raise HTTPException(502, "Unexpected Document AI job status")
        return state

    async def results(job):
        state = await status(job)
        if state not in ("completed", "partially_completed"):
            return {"status": state, "operation": job["operation"]}
        result = await request_json(SARVAM + "/doc-ai/v1/job/" + job["upstream"] + "/results",
                                    method="GET", headers=sarvam_headers())
        if not isinstance(result, dict):
            raise HTTPException(502, "Invalid Document AI result")
        if job["operation"] == "parse":
            return {"status": state, "operation": "parse", "pages": normalize_pages(result)}
        if not isinstance(result.get("result"), dict):
            raise HTTPException(502, "Document AI returned invalid extraction")
        return {"status": state, "operation": "extract", "result": result["result"], "annotations": result.get("annotations")}

    @app.get("/cowork/sarvam/document/{job_id}")
    async def get_job(job_id: UUID, user=Depends(owner)):
        return await results(await run_in_threadpool(lookup_job, db, user, job_id))

    @app.delete("/cowork/sarvam/document/{job_id}")
    def forget(job_id: UUID, user=Depends(owner)):
        with db.connection() as c:
            if not db.run(c, "DELETE FROM document_jobs WHERE owner=? AND id=?", (user, str(job_id))).rowcount:
                raise HTTPException(404, "Document job not found")
        return {"forgotten": True, "scope": "gateway mapping only; provider retention policy applies"}

    @app.get("/cowork/sarvam/document/{job_id}/xlsx")
    async def xlsx(job_id: UUID, user=Depends(owner)):
        job = await run_in_threadpool(lookup_job, db, user, job_id)
        if job["operation"] != "extract":
            raise HTTPException(422, "XLSX requires an extraction job")
        result = await results(job)
        if result["status"] != "completed":
            raise HTTPException(409, "Wait for complete extraction")
        return Response(await run_in_threadpool(spreadsheet, result["result"]), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Cache-Control": "no-store", "Content-Disposition": 'attachment; filename="kerallm-extracted.xlsx"'})

    @app.post("/cowork/sarvam/document/{job_id}/pdf")
    async def pdf(job_id: UUID, file: UploadFile = File(...), user=Depends(owner)):
        job = await run_in_threadpool(lookup_job, db, user, job_id)
        if job["operation"] != "parse":
            raise HTTPException(422, "Searchable PDF requires an OCR job")
        data, mime, _ = await document_bytes(file)
        if hashlib.sha256(data).hexdigest() != job["digest"] or mime != job["mime"]:
            raise HTTPException(422, "Select the exact original document")
        result = await results(job)
        if result["status"] != "completed":
            raise HTTPException(409, "Wait for complete OCR")
        return Response(await run_in_threadpool(searchable_pdf, data, mime, result["pages"]), media_type="application/pdf",
                        headers={"Cache-Control": "no-store", "Content-Disposition": 'attachment; filename="kerallm-searchable.pdf"'})
