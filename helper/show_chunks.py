"""Show ten random chunks from the scratch index."""
import random

import chromadb

col = chromadb.PersistentClient(path="../chroma").get_collection("booklets")
saved = col.get()
for i in random.sample(range(len(saved["ids"])), 10):
    tags = saved["metadatas"][i]
    print("-" * 60)
    print(f"{saved['ids'][i]} ({tags['card']}, {tags['page']})")
    print(saved["documents"][i])