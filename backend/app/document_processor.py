"""
Extract and chunk text from uploaded PDF and DOCX files.

Supported chunking strategies (selectable per upload):

- ``fixed``      Default. Fixed-size character windows with overlap.
- ``recursive``  Splits on a hierarchy (paragraph → sentence → word) until
                 each piece fits in ``chunk_size``; preserves natural boundaries.
- ``paragraph``  One chunk per paragraph (merging short ones up to ``chunk_size``).
- ``sentence``   Packs whole sentences into ``chunk_size`` windows; never cuts mid-sentence.
"""
import io
import re
from typing import List

SUPPORTED_STRATEGIES = ("fixed", "recursive", "paragraph", "sentence")
DEFAULT_STRATEGY = "fixed"


def extract_text_from_pdf(file_bytes: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    parts = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            parts.append(text.strip())
    return "\n\n".join(parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    parts = []
    for para in doc.paragraphs:
        if para.text and para.text.strip():
            parts.append(para.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n\n".join(parts)


def extract_text(filename: str, file_bytes: bytes) -> str:
    lower = (filename or "").lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    if lower.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    raise ValueError("Unsupported file type. Upload PDF or DOCX only.")


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"[ \t]+", " ", (text or "").strip())


def _split_paragraphs(text: str) -> List[str]:
    parts = re.split(r"\n{2,}|\r\n{2,}", text or "")
    return [p.strip() for p in parts if p and p.strip()]


_SENTENCE_RE = re.compile(r"(?<=[\.!?])\s+(?=[A-Z0-9\u0600-\u06FF])")


def _split_sentences(text: str) -> List[str]:
    text = (text or "").strip()
    if not text:
        return []
    rough = _SENTENCE_RE.split(text)
    out: List[str] = []
    for piece in rough:
        piece = piece.strip()
        if piece:
            out.append(piece)
    return out


def _chunk_fixed(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    normalized = re.sub(r"\s+", " ", text or "").strip()
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: List[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        piece = normalized[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(normalized):
            break
        start = max(end - chunk_overlap, start + 1)
    return chunks


def _pack(units: List[str], chunk_size: int, chunk_overlap: int, joiner: str) -> List[str]:
    """Greedily pack textual units into <= chunk_size with a small tail overlap."""
    chunks: List[str] = []
    buf = ""
    for unit in units:
        unit = unit.strip()
        if not unit:
            continue
        if len(unit) > chunk_size:
            if buf:
                chunks.append(buf.strip())
                buf = ""
            chunks.extend(_chunk_fixed(unit, chunk_size, chunk_overlap))
            continue
        candidate = unit if not buf else f"{buf}{joiner}{unit}"
        if len(candidate) <= chunk_size:
            buf = candidate
        else:
            if buf:
                chunks.append(buf.strip())
            if chunk_overlap > 0 and chunks:
                tail = chunks[-1][-chunk_overlap:]
                buf = f"{tail}{joiner}{unit}" if tail else unit
            else:
                buf = unit
    if buf.strip():
        chunks.append(buf.strip())
    return chunks


def _chunk_paragraph(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    paragraphs = _split_paragraphs(_normalize_whitespace(text))
    if not paragraphs:
        return _chunk_fixed(text, chunk_size, chunk_overlap)
    return _pack(paragraphs, chunk_size, chunk_overlap, joiner="\n\n")


def _chunk_sentence(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    sentences = _split_sentences(_normalize_whitespace(text))
    if not sentences:
        return _chunk_fixed(text, chunk_size, chunk_overlap)
    return _pack(sentences, chunk_size, chunk_overlap, joiner=" ")


def _chunk_recursive(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Recursive split: paragraphs → sentences → fixed window, like LangChain's splitter."""
    normalized = _normalize_whitespace(text)
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [normalized]

    paragraph_chunks = _chunk_paragraph(normalized, chunk_size, chunk_overlap)
    refined: List[str] = []
    for piece in paragraph_chunks:
        if len(piece) <= chunk_size:
            refined.append(piece)
            continue
        sentence_chunks = _chunk_sentence(piece, chunk_size, chunk_overlap)
        for s in sentence_chunks:
            if len(s) <= chunk_size:
                refined.append(s)
            else:
                refined.extend(_chunk_fixed(s, chunk_size, chunk_overlap))
    return refined


def normalize_strategy(strategy: str) -> str:
    """Return a valid strategy name; falls back to DEFAULT_STRATEGY for unknown input."""
    if not strategy:
        return DEFAULT_STRATEGY
    s = str(strategy).strip().lower()
    if s in SUPPORTED_STRATEGIES:
        return s
    return DEFAULT_STRATEGY


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    strategy: str = DEFAULT_STRATEGY,
) -> List[str]:
    """Split text using the selected strategy. Unknown strategy → ``fixed``."""
    strategy = normalize_strategy(strategy)
    if strategy == "recursive":
        return _chunk_recursive(text, chunk_size, chunk_overlap)
    if strategy == "paragraph":
        return _chunk_paragraph(text, chunk_size, chunk_overlap)
    if strategy == "sentence":
        return _chunk_sentence(text, chunk_size, chunk_overlap)
    return _chunk_fixed(text, chunk_size, chunk_overlap)
