import pytest
from pydantic import ValidationError

from ai_engineer_exercises.schemas.documents import (
    Document,
    DocumentChunk,
    SearchQuery,
    SearchResult,
)

VALID_ID = 123_456


# --- SearchResult: JSON round-trip + DoD (vadný JSON vyhodí ValidationError) ---


def test_search_result_roundtrip_json():
    result = SearchResult(
        document_id=VALID_ID, chunk_id=1, chunk_text="Sample chunk text", score=0.5
    )
    parsed = SearchResult.model_validate_json(result.model_dump_json())
    assert parsed.score == 0.5


def test_search_result_rejects_out_of_range_score():
    bad = (
        '{"document_id": 123456, "chunk_id": 1, '
        '"chunk_text": "Sample chunk text", "score": 1.5}'
    )
    with pytest.raises(ValidationError):
        SearchResult.model_validate_json(bad)


# --- Document ---


def test_document_valid():
    doc = Document(document_id=VALID_ID, text="hello world", source="wiki")
    assert doc.text == "hello world"
    assert doc.metadata is None  # metadata je volitelné


def test_document_strips_whitespace():
    # str_strip_whitespace=True: okrajové mezery se ořežou před validací
    doc = Document(document_id=VALID_ID, text="  hello  ", source="wiki")
    assert doc.text == "hello"


def test_document_rejects_whitespace_only_text():
    # "   " se ořízne na "" a spadne na min_length=1
    with pytest.raises(ValidationError):
        Document(document_id=VALID_ID, text="   ", source="wiki")


@pytest.mark.parametrize("bad_id", [999, 1_234_567, -123_456, 0])
def test_document_rejects_non_six_digit_id(bad_id):
    with pytest.raises(ValidationError):
        Document(document_id=bad_id, text="hello", source="wiki")


def test_document_forbids_extra_field():
    # extra="forbid": neznámé pole vyhodí chybu (ne tiché ignorování)
    with pytest.raises(ValidationError):
        Document(document_id=VALID_ID, text="hello", source="wiki", bogus="x")


# --- DocumentChunk ---


def test_document_chunk_valid():
    chunk = DocumentChunk(document_id=VALID_ID, chunk_id=1, chunk_text="abc")
    assert chunk.chunk_text == "abc"


def test_chunk_rejects_whitespace():
    with pytest.raises(ValidationError):
        DocumentChunk(document_id=VALID_ID, chunk_id=1, chunk_text="   ")


@pytest.mark.parametrize("bad_id", [999, 1_234_567, -1])
def test_chunk_rejects_non_six_digit_id(bad_id):
    with pytest.raises(ValidationError):
        DocumentChunk(document_id=bad_id, chunk_id=1, chunk_text="abc")


# --- SearchQuery ---


@pytest.mark.parametrize("bad_text", ["", "   ", "\n\t"])
def test_query_rejects_empty_text(bad_text):
    with pytest.raises(ValidationError):
        SearchQuery(query_text=bad_text)


def test_query_valid():
    query = SearchQuery(query_text="hello")
    assert query.query_text == "hello"
