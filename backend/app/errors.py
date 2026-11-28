"""Error type used everywhere in the pipeline.

Every error has a short CODE (see docs/API_CONTRACT.md section 6) so the
website and Streamlit app can show a clear message.
"""
from __future__ import annotations

# HTTP status for each error code
HTTP_STATUS = {
    "NOT_DICOM": 400,
    "NOT_HEAD": 422,
    "UNSUPPORTED_MODALITY": 415,
    "TOO_FEW_SLICES": 422,
    "TOO_LARGE": 413,
    "CORRUPT_FILE": 422,
    "MODEL_ERROR": 500,
    "NOT_FOUND": 404,
    "BAD_REQUEST": 400,
}


class PipelineError(Exception):
    """Raised when an input cannot be analysed. Carries a contract error code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    @property
    def status_code(self) -> int:
        return HTTP_STATUS.get(self.code, 400)

    def to_dict(self) -> dict:
        return {"error": {"code": self.code, "message": self.message}}
