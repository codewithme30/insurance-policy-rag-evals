"""Write requirements.txt with the exact version of each library."""
from importlib.metadata import version
from pathlib import Path

LIBRARIES = ["pymupdf", "tokenizers", "chromadb", "requests", "pyyaml", "anthropic",
             "streamlit", "deepeval", "pytest", "python-dotenv"]

lines = [f"{name}=={version(name)}" for name in LIBRARIES]
Path("requirements.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))