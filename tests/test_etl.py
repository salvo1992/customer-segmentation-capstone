"""Small deterministic tests for notebook functions, without real customer data."""
import ast
from pathlib import Path
import unittest
import pandas as pd
import numpy as np
import nbformat

nb = nbformat.read(Path(__file__).resolve().parents[1] / "customer_segmentation.ipynb", as_version=4)
ns = {"pd": pd, "np": np}
for cell in nb.cells:
    if cell.cell_type != "code" or not set(cell.metadata.get("tags", [])) & {"clean", "rfm"}:
        continue
    for node in ast.parse(cell.source).body:
        if isinstance(node, ast.FunctionDef):
            exec(compile(ast.Module(body=[node],type_ignores=[]),"<notebook-function>","exec"),ns)

class TestETL(unittest.TestCase):
    def setUp(self):
        names = ["Invoice","StockCode","Description","Quantity","InvoiceDate","Price","Customer ID","Country"]
        rows = [
            ["1","12345","A",2,"2011-01-01",5,10001,"UK"],
            ["1","12346","B",1,"2011-01-01",4,10001,"UK"],
            ["2","12345","A",1,"2011-01-03",5,10001,"UK"],
            ["C3","12345","A",-1,"2011-01-04",5,10001,"UK"],
            ["4","POST","Postage",1,"2011-01-04",7,10001,"UK"],
            ["5","12345","A",1,"invalid",5,10001,"UK"],
            ["6","12345","A",1,"2011-01-04",5,None,"UK"],
            ["1","12345","A",2,"2011-01-01",5,10001,"UK"],
        ]
        self.raw = pd.DataFrame(rows,columns=names)
    def test_quality_and_revenue(self):
        sales,audit,coverage=ns["clean_transactions"](self.raw)
        self.assertEqual(len(sales),3)
        self.assertEqual(audit.Rows.sum(),8)
        self.assertEqual(sales.TotalSpend.sum(),19)
        self.assertEqual(coverage["all_gross"],24)
        self.assertEqual(coverage["anonymous_gross"],5)
        self.assertEqual(coverage["negative_returns_gbp"],5)
    def test_rfm_distinct_invoices_and_days(self):
        sales,_,_=ns["clean_transactions"](self.raw)
        row=ns["make_rfm"](sales,pd.Timestamp("2011-01-04")).iloc[0]
        self.assertEqual(row.Frequency,2)
        self.assertEqual(row.Monetary,19)
        self.assertEqual(row.Recency,1)

if __name__ == "__main__":
    unittest.main()
