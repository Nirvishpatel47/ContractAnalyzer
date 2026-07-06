"""
pdf_parser.py
Directly reuses your existing PDFParser.py logic and ParsePDF function.
Only minimal stubs added for Security + RAG modules so it runs as a standalone project (max 10 files total).
Image analysis for figures is stubbed to keep dependencies light — text, tables, and OCR remain fully functional via docling.
"""

import os
import logging
from pathlib import Path
import asyncio

from dotenv import load_dotenv
from PIL import Image

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
from docling.backend.pypdfium2_backend import PyPdfiumDocumentBackend

load_dotenv()

# === Stubs for your missing internal modules (Security + RAG) ===
def load_env_from_secret(key: str) -> str:
    return os.getenv(key)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("PDFParser")

async def analyze_image(img: Image.Image) -> str:
    """
    Placeholder for your RAG.Vision_models.analyze_image
    Returns a simple note instead of calling a vision model.
    This keeps the project lightweight. Text/tables/OCR from docling are still fully used.
    For contract PDFs, the main value is in the text content anyway.
    """
    return "[Figure detected] Visual content present in document (detailed vision analysis disabled in this lightweight standalone version to minimize dependencies)."


# === Your original PDF pipeline options (unchanged) ===
opts = PdfPipelineOptions()
opts.do_ocr = True
opts.ocr_options = RapidOcrOptions()
opts.do_table_structure = True
opts.images_scale = 4.0
opts.generate_picture_images = True

converter = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(
            pipeline_options=opts,
            backend=PyPdfiumDocumentBackend
        )
    }
)


async def ParsePDF(pdf_path: str) -> str:
    """
    Your original ParsePDF function — imported and used directly by app.py
    Extracts full markdown (text + tables) + saves figures + runs analysis on them.
    """
    try:
        result = converter.convert(pdf_path)
        doc = result.document

        parts = []
        parts.append("# PDF CONTENT\n")
        parts.append(doc.export_to_markdown())

        img_dir = Path("extracted_figures")
        img_dir.mkdir(exist_ok=True)

        for i, pic in enumerate(doc.pictures, start=1):
            img = pic.get_image(doc)
            if img is None:
                continue

            img_path = img_dir / f"figure_{i}.png"
            img.save(img_path)

            analysis = await analyze_image(img)
            parts.append(f"\n\n# FIGURE {i}\n")
            parts.append(f"Image: {img_path.name}\n")
            parts.append(analysis)

        final_md = "\n".join(parts)
        return final_md

    except Exception as e:
        logger.error(f"PDFParser.ParsePDF error: {e}")
        return False


# Quick test
if __name__ == "__main__":
    print(asyncio.run(ParsePDF(r"F:\Testing\sample-pdf-a4-size-65kb.pdf")))  # update path for local test