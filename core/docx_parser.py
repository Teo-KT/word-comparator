"""
문서 파싱 모듈: .docx 파일 로드 유틸리티.
실제 비교/빌드는 docx_builder에서 XML 직접 처리.
"""

from pathlib import Path
from docx import Document


def load_document(path: str | Path) -> Document:
    """
    .docx 파일을 로드하여 Document 객체를 반환합니다.

    Args:
        path: .docx 파일 경로

    Returns:
        Document 객체
    """
    return Document(path)
