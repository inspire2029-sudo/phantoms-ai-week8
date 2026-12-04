from __future__ import annotations

import argparse
import os
import re
import unicodedata
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from fastembed import TextEmbedding
from pypdf import PdfReader

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

DB_PATH = Path(os.getenv("CHROMA_PATH", str(PROJECT_ROOT / "chroma_db" / "w8d1_chroma")))
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "w8d1_large_1600_250")
EMBED_MODEL = os.getenv(
    "EMBED_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
SOURCE_PDF = PROJECT_ROOT / "data" / "source_document.pdf"
SOURCE_NAME = "SGDS_SWARM_Engineering_Report_Civil_Edition(4) (1).pdf"
CHUNK_SIZE = 1600
CHUNK_OVERLAP = 250


def load_pages() -> tuple[list[dict[str, object]], int]:
    if not SOURCE_PDF.is_file():
        raise FileNotFoundError(
            f"ملف المصدر مش موجود في {SOURCE_PDF}\n"
            "حطي التقرير داخل data باسم source_document.pdf"
        )

    reader = PdfReader(str(SOURCE_PDF))
    pages: list[dict[str, object]] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = unicodedata.normalize("NFC", page.extract_text() or "")
        text = re.sub(r"[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069\\ufeff]", "", text)
        text = re.sub(r"[ \\t]+", " ", text)
        text = re.sub(r"\\n{3,}", "\\n\\n", text).strip()
        if text:
            pages.append({"page": page_number, "text": text})

    if len(pages) < 5:
        raise ValueError(f"النص اتسحب من {len(pages)} صفحات بس وده مش كفاية للفهرسة")

    return pages, len(reader.pages)


def split_chunks(pages: list[dict[str, object]]) -> list[dict[str, object]]:
    step = CHUNK_SIZE - CHUNK_OVERLAP
    chunks: list[dict[str, object]] = []

    for page in pages:
        page_number = int(page["page"])
        page_text = str(page["text"])
        start = chunk_index = 0

        while start < len(page_text):
            content = page_text[start:start + CHUNK_SIZE].strip()
            if content:
                chunks.append({
                    "id": f"w8d1_p{page_number:03d}_c{chunk_index:04d}",
                    "text": content,
                    "metadata": {
                        "source_file": SOURCE_NAME,
                        "page_number": page_number,
                        "chunk_index": chunk_index,
                        "chunk_size_chars": CHUNK_SIZE,
                        "overlap_chars": CHUNK_OVERLAP,
                    },
                })
                chunk_index += 1

            if start + CHUNK_SIZE >= len(page_text):
                break
            start += step

    return chunks


def index_chunks(collection: chromadb.Collection, embedder: TextEmbedding, chunks: list[dict[str, object]]) -> None:
    for start in range(0, len(chunks), 64):
        batch = chunks[start:start + 64]
        documents = [str(item["text"]) for item in batch]
        vectors = [vector.tolist() for vector in embedder.embed(documents)]

        collection.upsert(
            ids=[str(item["id"]) for item in batch],
            documents=documents,
            metadatas=[item["metadata"] for item in batch],
            embeddings=vectors,
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the W8D1 Chroma index once, or verify the existing index."
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Delete and rebuild the configured collection",
    )
    args = parser.parse_args()

    client = chromadb.PersistentClient(path=str(DB_PATH))
    existing_names = {item.name for item in client.list_collections()}

    if COLLECTION_NAME in existing_names and not args.rebuild:
        collection = client.get_collection(COLLECTION_NAME)
        if collection.count() < 1:
            print(f"[ERROR] Collection {COLLECTION_NAME} exists but is empty")
            return 1
        print("[INDEX] Existing collection found")
        print(f"[INDEX] Collection: {COLLECTION_NAME}")
        print(f"[INDEX] Chunks: {collection.count()}")
        print("[INDEX] No indexing was performed")
        return 0

    if not SOURCE_PDF.is_file():
        print(f"[ERROR] Source document not found: {SOURCE_PDF}")
        print("[ACTION] Put the source PDF at data/source_document.pdf")
        return 1

    if COLLECTION_NAME in existing_names:
        client.delete_collection(COLLECTION_NAME)
        print(f"[INDEX] Removed collection {COLLECTION_NAME}")

    pages, page_count = load_pages()
    chunks = split_chunks(pages)
    if not chunks:
        print("[ERROR] No text chunks were extracted from the PDF")
        return 1

    print(f"[SOURCE] PDF pages: {page_count}")
    print(f"[SOURCE] Text pages: {len(pages)}")
    print(f"[CHUNKS] Prepared: {len(chunks)}")
    print(f"[MODEL] Loading embedding model: {EMBED_MODEL}")

    embedder = TextEmbedding(model_name=EMBED_MODEL)
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    index_chunks(collection, embedder, chunks)

    print("[INDEX] Indexing completed")
    print(f"[INDEX] Collection: {COLLECTION_NAME}")
    print(f"[INDEX] Chunks: {collection.count()}")
    print(f"[INDEX] Database: {DB_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
