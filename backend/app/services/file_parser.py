import io
from pathlib import Path
from typing import Tuple
from fastapi import HTTPException, status
from app.config import get_settings

settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MIN_EXTRACTED_CHARS = 40


def validate_file_metadata(filename: str, file_bytes: bytes) -> str:
    """Validate file extension, size, and magic header."""
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required.",
        )

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload a PDF or DOCX file.",
        )

    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(file_bytes) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB.",
        )

    # Magic byte check
    if ext == ".pdf" and not file_bytes.lstrip().startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file: file signature does not match PDF format.",
        )
    if ext == ".docx" and not file_bytes.startswith(b"PK"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid DOCX file: file signature does not match DOCX archive format.",
        )

    return ext.lstrip(".")


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using PyMuPDF first, falling back to pdfplumber."""
    text_parts = []
    try:
        import fitz  # PyMuPDF

        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            for page in doc:
                page_text = page.get_text("text")
                if page_text:
                    text_parts.append(page_text)
    except Exception:
        text_parts = []

    combined = "\n".join(text_parts).strip()
    if len(combined) >= MIN_EXTRACTED_CHARS:
        return combined

    # Fallback to pdfplumber
    try:
        import pdfplumber

        fallback_parts = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text:
                    fallback_parts.append(page_text)
        combined = "\n".join(fallback_parts).strip()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to read PDF file. It may be corrupted or encrypted ({exc}).",
        )

    if len(combined) < MIN_EXTRACTED_CHARS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Could not extract readable text from this PDF. It appears to be a scanned "
                "image-only PDF or empty document. Please upload a text-based PDF or DOCX."
            ),
        )

    return combined


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from DOCX paragraphs and tables."""
    try:
        from docx import Document

        doc = Document(io.BytesIO(file_bytes))
        parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        combined = "\n".join(parts).strip()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to read DOCX file. It may be corrupted ({exc}).",
        )

    if len(combined) < MIN_EXTRACTED_CHARS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="DOCX file does not contain enough readable text to analyze.",
        )
    return combined


def parse_resume_file(filename: str, file_bytes: bytes) -> Tuple[str, str]:
    """Validate and extract text from an uploaded PDF or DOCX file."""
    file_type = validate_file_metadata(filename, file_bytes)
    if file_type == "pdf":
        text = extract_text_from_pdf(file_bytes)
    else:
        text = extract_text_from_docx(file_bytes)
    return file_type, text
