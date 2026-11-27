from langchain_core.documents import Document

from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)


MAX_CHUNK_SIZE = 2000
CHUNK_OVERLAP = 200


def split_docs(documents):
    """
    Split documents using Markdown headings first.

    Recursively split only sections exceeding MAX_CHUNK_SIZE.
    Preserve original and heading metadata on every chunk.
    """

    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
            ("####", "Header 4"),
        ],
        strip_headers=False,
    )

    recursive_splitter = RecursiveCharacterTextSplitter(
        chunk_size=MAX_CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            "",
        ],
    )

    final_chunks = []

    for document in documents:

        if not document.page_content.strip():
            continue

        # Step 1: Split content by Markdown headings.
        sections = header_splitter.split_text(
            document.page_content
        )

        for section in sections:

            # Original metadata + heading metadata.
            metadata = {
                **document.metadata,
                **section.metadata,
            }

            section_document = Document(
                page_content=section.page_content,
                metadata=metadata,
            )

            # Step 2: Recursively split only oversized sections.
            if len(section.page_content) > MAX_CHUNK_SIZE:

                chunks = recursive_splitter.split_documents(
                    [section_document]
                )

            else:
                chunks = [section_document]

            final_chunks.extend(chunks)

    # Assign chunk indexes for debugging.
    for index, chunk in enumerate(final_chunks):
        chunk.metadata["chunk_index"] = index

    print(f"Total chunks created: {len(final_chunks)}")

    return final_chunks
