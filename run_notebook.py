"""Execute all analytical notebook cells; skip installation and the live Dash server."""
from pathlib import Path
import nbformat
from nbclient import NotebookClient
root = Path(__file__).resolve().parent
path = root / "customer_segmentation.ipynb"
nb = nbformat.read(path, as_version=4)
client = NotebookClient(nb, timeout=600, kernel_name="python3",
                        resources={"metadata":{"path":str(root)}}, skip_cells_with_tag="interactive")
# The install cell is needed in Colab but dependencies are installed via requirements locally.
for cell in nb.cells:
    if "install" in cell.metadata.get("tags", []):
        cell.metadata["tags"].append("interactive")
client.execute()
for cell in nb.cells:
    if "install" in cell.metadata.get("tags", []):
        cell.metadata["tags"].remove("interactive")
nbformat.write(nb, path)
print("All analytical cells executed; inline server cell is available for interactive use.")
