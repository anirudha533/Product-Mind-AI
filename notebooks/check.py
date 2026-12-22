"""Execute the four default notebook paths in fresh kernels without saving outputs."""
import os
from pathlib import Path

import nbformat
from nbclient import NotebookClient

here = Path(__file__).resolve().parent
os.environ["PRODUCTMIND_NOTEBOOK_TRAIN"] = "preview"
books = sorted(here.glob("[0-9][0-9]_*.ipynb"))
assert len(books) == 4
for path in books:
    book = nbformat.read(path, as_version=4)
    nbformat.validate(book)
    NotebookClient(book, timeout=180, kernel_name="python3").execute(cwd=str(here))
    nbformat.validate(book)
    print("PASS", path.name, flush=True)
