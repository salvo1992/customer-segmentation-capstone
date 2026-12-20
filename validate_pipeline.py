"""Run notebook Python cells without a Jupyter server (CI or restricted hosts)."""
from pathlib import Path
import contextlib
import io
import os
import traceback
import nbformat

root = Path(__file__).resolve().parent
os.chdir(root)
path = root / "customer_segmentation.ipynb"
nb = nbformat.read(path, as_version=4)
namespace = {"__name__": "__main__"}
for index, cell in enumerate(nb.cells):
    if cell.cell_type != "code" or set(cell.metadata.get("tags", [])) & {"install", "interactive"}:
        continue
    print(f"Checking cell {index}: {cell.metadata.get('tags')}", flush=True)
    stream = io.StringIO()
    try:
        with contextlib.redirect_stdout(stream):
            exec(compile(cell.source, f"notebook-cell-{index}", "exec"), namespace)
    except Exception:
        print(stream.getvalue())
        traceback.print_exc()
        raise
    print(stream.getvalue(), flush=True)
print("All analytical and dashboard checks passed.")
