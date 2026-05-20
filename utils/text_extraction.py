import os
from PyPDF2 import PdfReader
from docx import Document

def extract_text(file_path):
    """
    Extracts text from PDF, DOCX, or TXT file based on extension.
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        if ext == '.pdf':
            return _extract_from_pdf(file_path)
        elif ext == '.docx':
            return _extract_from_docx(file_path)
        elif ext == '.txt':
            return _extract_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")
    except Exception as e:
        raise Exception(f"Failed to extract text from {file_path}: {e}")

def _extract_from_pdf(file_path):
    text = ""
    with open(file_path, 'rb') as f:
        reader = PdfReader(f)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

def _extract_from_docx(file_path):
    doc = Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])

def _extract_from_txt(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()
