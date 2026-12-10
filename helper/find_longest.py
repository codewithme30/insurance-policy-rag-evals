"""Show the longest chunks in the search index."""
import chromadb
from tokenizers import Tokenizer

tokenizer = Tokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
tokenizer.no_truncation()
tokenizer.no_padding()

col = chromadb.PersistentClient(path="../chroma").get_collection("booklets")
saved = col.get()
sizes = sorted(
    ((len(tokenizer.encode(text).ids), chunk_id, text)
     for chunk_id, text in zip(saved["ids"], saved["documents"])),
    reverse=True)
for size, chunk_id, text in sizes[:5]:
    print("-" * 60)
    print(f"{size} tokens  {chunk_id}")
    print(text[:400])
print(f"\nChunks over 256 tokens: {sum(1 for size, _, _ in sizes if size > 256)}")