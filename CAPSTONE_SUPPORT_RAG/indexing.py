from pathlib import Path
import os
import chromadb
from dotenv import load_dotenv
from fastembed import TextEmbedding

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
KB = ROOT / "kb"
DB = Path(os.getenv("CHROMA_PATH", str(ROOT / "chroma_db")))
COLLECTION = os.getenv("CHROMA_COLLECTION", "docker_support")
MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
SIZE = int(os.getenv("CHUNK_SIZE", "700"))
OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))

def chunks(text: str, size: int = SIZE, overlap: int = OVERLAP):
    step = size - overlap
    for start in range(0, len(text), step):
        piece = text[start:start + size].strip()
        if piece:
            yield piece
        if start + size >= len(text):
            break

def main():
    docs = []
    for path in sorted(KB.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        for i, piece in enumerate(chunks(raw)):
            docs.append((f"{path.stem}-{i}", piece, {"source": path.name, "url": next((line[8:] for line in raw.splitlines() if line.startswith("Source: ")), ""), "chunk": i}))
    if not docs:
        raise RuntimeError("Knowledge Base is empty.")
    embedder = TextEmbedding(model_name=MODEL)
    client = chromadb.PersistentClient(path=str(DB))
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    collection = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    for start in range(0, len(docs), 64):
        batch = docs[start:start+64]
        vectors = [v.tolist() for v in embedder.embed([d[1] for d in batch])]
        collection.add(ids=[d[0] for d in batch], documents=[d[1] for d in batch], metadatas=[d[2] for d in batch], embeddings=vectors)
    print(f"[INDEX] source_files={len(list(KB.glob('*.md')))} chunks={collection.count()} collection={COLLECTION}")

if __name__ == "__main__":
    main()
