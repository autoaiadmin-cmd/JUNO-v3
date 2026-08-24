from pathlib import Path
from typing import Any, Dict, List
import pandas as pd


class ExcelParser:
    """Parses Excel spreadsheets (.xlsx, .xls) and CSV files into formatted table representations."""
    
    @staticmethod
    def parse_file(file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        ext = path.suffix.lower()
        
        sheets_data = []
        full_text_parts = []
        
        if ext == ".csv":
            df = pd.read_csv(file_path)
            markdown_table = df.to_markdown(index=False)
            sheets_data.append({"sheet_name": "Sheet1", "data": df.to_dict(orient="records")})
            full_text_parts.append(f"--- CSV DATA TABLE ---\n{markdown_table}")
        else:
            excel_file = pd.ExcelFile(file_path)
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                # Drop rows/columns that are all NaN
                df = df.dropna(how="all").dropna(axis=1, how="all")
                markdown_table = df.to_markdown(index=False) if not df.empty else "(Empty Sheet)"
                sheets_data.append({
                    "sheet_name": sheet_name,
                    "rows": len(df),
                    "data": df.head(100).to_dict(orient="records")
                })
                full_text_parts.append(f"--- SHEET: {sheet_name} ---\n{markdown_table}")
                
        return {
            "text": "\n\n".join(full_text_parts),
            "sheets": sheets_data,
            "is_scanned": False
        }


excel_parser = ExcelParser()
