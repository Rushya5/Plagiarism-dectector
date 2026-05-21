"""
file_handler.py
---------------
Centralised file-handling utilities:
  - Allowed extension validation
  - Secure save / cleanup
  - File-size guard
"""

import os
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_MB   = 20   # Reject files larger than this


def allowed_file(filename: str) -> bool:
    """Return True if the file extension is in the allowed set."""
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def save_upload(file_obj, upload_folder: str) -> str:
    """
    Securely save an uploaded file to upload_folder.

    Parameters
    ----------
    file_obj      : werkzeug FileStorage object
    upload_folder : absolute path to the uploads directory

    Returns
    -------
    Full path to the saved file.

    Raises
    ------
    ValueError  : unsupported extension or file too large
    IOError     : disk write failure
    """
    filename = secure_filename(file_obj.filename)
    if not filename:
        raise ValueError("Invalid filename.")

    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    os.makedirs(upload_folder, exist_ok=True)
    filepath = os.path.join(upload_folder, filename)
    file_obj.save(filepath)

    # Size check after save (simpler than streaming)
    size_mb = os.path.getsize(filepath) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        os.remove(filepath)
        raise ValueError(
            f"File too large ({size_mb:.1f} MB). "
            f"Maximum allowed size is {MAX_FILE_SIZE_MB} MB."
        )

    return filepath


def cleanup(filepath: str):
    """Remove a file if it exists (used after analysis to free disk space)."""
    try:
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
    except OSError:
        pass   # Non-fatal – log in production
