from rag_assistant.pdf_loader import PDFPage
from rag_assistant.text_splitter import split_pages, split_text


def test_splits_normal_text_without_cutting_words():
    chunks = split_text("alpha beta gamma delta epsilon", chunk_size=12, chunk_overlap=0)

    assert [chunk.text for chunk in chunks] == ["alpha beta", "gamma delta", "epsilon"]
    assert all(len(chunk.text) <= 12 for chunk in chunks)


def test_short_document_returns_one_chunk():
    chunks = split_text("A short document.", chunk_size=40, chunk_overlap=5)

    assert len(chunks) == 1
    assert chunks[0].text == "A short document."
    assert chunks[0].metadata == {"chunk_index": 0}


def test_empty_or_whitespace_text_returns_no_chunks():
    assert split_text("") == []
    assert split_text(" \n  \t ") == []


def test_overlap_repeats_complete_words():
    chunks = split_text("alpha beta gamma delta", chunk_size=12, chunk_overlap=5)

    assert len(chunks) == 3
    assert chunks[0].text == "alpha beta"
    assert chunks[1].text == "beta gamma"
    assert chunks[2].text == "gamma delta"


def test_pdf_page_numbers_and_global_chunk_indexes_are_preserved():
    pages = [
        PDFPage(page_number=1, text="Text from the first page."),
        PDFPage(page_number=2, text="Text from the second page."),
    ]

    chunks = split_pages(pages, chunk_size=40, chunk_overlap=5)

    assert [chunk.metadata["page_number"] for chunk in chunks] == [1, 2]
    assert [chunk.metadata["chunk_index"] for chunk in chunks] == [0, 1]
    assert "first page" in chunks[0].text
    assert "second page" in chunks[1].text


def test_long_word_is_kept_intact():
    chunks = split_text("supercalifragilisticexpialidocious next", chunk_size=8, chunk_overlap=0)

    assert chunks[0].text == "supercalifragilisticexpialidocious"
    assert chunks[1].text == "next"


def test_invalid_chunk_sizes_are_rejected():
    import pytest

    with pytest.raises(ValueError, match="chunk_size"):
        split_text("text", chunk_size=0)
    with pytest.raises(ValueError, match="smaller than chunk_size"):
        split_text("text", chunk_size=10, chunk_overlap=10)
