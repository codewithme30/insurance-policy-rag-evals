"""Search the booklets. Example: python sample_search.py "How long my flight should be delayed?" """
import sys

import chromadb

col = chromadb.PersistentClient(path="../chroma").get_collection("booklets")
found = col.query(query_texts=[sys.argv[1]], n_results=5)
for text, tags, distance in zip(found["documents"][0], found["metadatas"][0], found["distances"][0]):
    print(f"{distance:.2f}  {tags['card']}, page {tags['page']}")
    print(f"    {' '.join(text.split())[:150]}...")

    