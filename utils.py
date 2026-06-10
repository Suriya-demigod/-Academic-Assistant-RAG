"""
utils.py – Document parsing, text extraction, image extraction, and chunking.

Supports: PDF, DOCX, PPTX, TXT, and images (JPG/PNG via OCR).
"""

import os
import io
import uuid
import logging
from typing import List, Tuple

from PIL import Image

import config

logger = logging.getLogger(__name__)

# ───────────────────────── helpers ──────────────────────────

def _safe_ocr(image: Image.Image) -> str:
    """Run OCR on a PIL Image. Returns empty string if Tesseract is unavailable."""
    try:
        import pytesseract
        return pytesseract.image_to_string(image)
    except Exception as exc:
        logger.warning("OCR unavailable or failed: %s", exc)
        return ""


def _save_extracted_image(image_bytes: bytes, ext: str = "png") -> str:
    """Save raw image bytes to the extracted-images folder; return the relative URL path.
    Returns empty string if the image is too small (likely blank/noise)."""
    # Skip tiny images (< 5 KB) — these are usually blank or PDF artifacts
    if len(image_bytes) < 5120:
        return ""
    fname = f"{uuid.uuid4().hex}.{ext}"
    dest = os.path.join(config.EXTRACTED_IMAGES_FOLDER, fname)
    with open(dest, "wb") as f:
        f.write(image_bytes)
    # Return path relative to /static/ so it can be served by Flask
    return f"/static/extracted/{fname}"


def allowed_file(filename: str) -> bool:
    """Check if a filename has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_EXTENSIONS


# ───────────────────────── text extractors ──────────────────────────

def extract_text_from_pdf(filepath: str) -> Tuple[str, List[str]]:
    """Extract text and embedded images from a PDF file."""
    from PyPDF2 import PdfReader

    text_parts: List[str] = []
    image_paths: List[str] = []

    try:
        reader = PdfReader(filepath)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

            # Extract images from the page
            if hasattr(page, "images"):
                for img in page.images:
                    try:
                        img_path = _save_extracted_image(img.data, "png")
                        image_paths.append(img_path)
                    except Exception as img_err:
                        logger.warning("Failed to extract PDF image: %s", img_err)
    except Exception as exc:
        logger.error("Error reading PDF %s: %s", filepath, exc)

    return "\n".join(text_parts), image_paths


def extract_text_from_docx(filepath: str) -> Tuple[str, List[str]]:
    """Extract text and embedded images from a DOCX file."""
    from docx import Document

    text_parts: List[str] = []
    image_paths: List[str] = []

    try:
        doc = Document(filepath)

        # Extract paragraph text
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)

        # Extract table text
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    text_parts.append(row_text)

        # Extract images
        for rel in doc.part.rels.values():
            if "image" in rel.reltype:
                try:
                    img_data = rel.target_part.blob
                    img_path = _save_extracted_image(img_data, "png")
                    image_paths.append(img_path)
                except Exception as img_err:
                    logger.warning("Failed to extract DOCX image: %s", img_err)
    except Exception as exc:
        logger.error("Error reading DOCX %s: %s", filepath, exc)

    return "\n".join(text_parts), image_paths


def extract_text_from_pptx(filepath: str) -> Tuple[str, List[str]]:
    """Extract text and images from a PPTX file."""
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    text_parts: List[str] = []
    image_paths: List[str] = []

    try:
        prs = Presentation(filepath)
        for slide_num, slide in enumerate(prs.slides, 1):
            slide_texts: List[str] = []
            for shape in slide.shapes:
                # Text extraction
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        if paragraph.text.strip():
                            slide_texts.append(paragraph.text.strip())

                # Table extraction
                if shape.has_table:
                    for row in shape.table.rows:
                        row_text = " | ".join(
                            cell.text.strip() for cell in row.cells if cell.text.strip()
                        )
                        if row_text:
                            slide_texts.append(row_text)

                # Image extraction
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    try:
                        img_data = shape.image.blob
                        img_path = _save_extracted_image(img_data, "png")
                        image_paths.append(img_path)
                    except Exception as img_err:
                        logger.warning("Failed to extract PPTX image: %s", img_err)

            if slide_texts:
                text_parts.append(f"[Slide {slide_num}]\n" + "\n".join(slide_texts))
    except Exception as exc:
        logger.error("Error reading PPTX %s: %s", filepath, exc)

    return "\n".join(text_parts), image_paths


def extract_text_from_txt(filepath: str) -> Tuple[str, List[str]]:
    """Extract text from a plain text file."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read(), []
    except Exception as exc:
        logger.error("Error reading TXT %s: %s", filepath, exc)
        return "", []


def extract_text_from_image(filepath: str) -> Tuple[str, List[str]]:
    """Run OCR on an image file. The image itself is also saved as an extracted image."""
    image_paths: List[str] = []
    text = ""

    try:
        img = Image.open(filepath)
        # Save a copy to extracted images so it can be shown alongside answers
        with open(filepath, "rb") as f:
            img_path = _save_extracted_image(f.read(), filepath.rsplit(".", 1)[-1].lower())
            image_paths.append(img_path)
        text = _safe_ocr(img)
    except Exception as exc:
        logger.error("Error processing image %s: %s", filepath, exc)

    return text, image_paths


# ───────────────────────── chunking ──────────────────────────

def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """
    Split text into overlapping chunks.

    Parameters
    ----------
    text : str
        The full document text.
    chunk_size : int, optional
        Maximum characters per chunk (default from config).
    overlap : int, optional
        Number of overlapping characters between chunks (default from config).

    Returns
    -------
    List[str]
        A list of text chunks.
    """
    if not text or not text.strip():
        return []

    chunk_size = chunk_size or config.CHUNK_SIZE
    overlap = overlap or config.CHUNK_OVERLAP

    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


# ───────────────────────── main dispatcher ──────────────────────────

EXTRACTORS = {
    "pdf":  extract_text_from_pdf,
    "docx": extract_text_from_docx,
    "pptx": extract_text_from_pptx,
    "txt":  extract_text_from_txt,
    "jpg":  extract_text_from_image,
    "jpeg": extract_text_from_image,
    "png":  extract_text_from_image,
}


def process_file(filepath: str) -> Tuple[List[str], List[str]]:
    """
    Process a single uploaded file: extract text + images, then chunk.

    Returns
    -------
    (chunks, image_paths)
        chunks      – list of text chunks ready for embedding
        image_paths – list of URL paths to extracted images
    """
    ext = filepath.rsplit(".", 1)[-1].lower()
    extractor = EXTRACTORS.get(ext)

    if extractor is None:
        logger.warning("No extractor for extension .%s", ext)
        return [], []

    text, image_paths = extractor(filepath)
    chunks = chunk_text(text)

    logger.info(
        "Processed %s → %d chunks, %d images",
        os.path.basename(filepath), len(chunks), len(image_paths),
    )
    return chunks, image_paths
