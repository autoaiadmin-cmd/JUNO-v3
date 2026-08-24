from pathlib import Path
from typing import Any, Dict
import docx


class DocxParser:
    """Parses Word documents (.docx) and plain text files."""
    
    @staticmethod
    def parse_file(file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        ext = path.suffix.lower()
        
        if ext in [".txt", ".log", ".json"]:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            return {"text": content, "is_scanned": False}
            
        # Docx file
        doc = docx.Document(file_path)
        full_text = []
        
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)
                
        for table in doc.tables:
            table_rows = []
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells]
                table_rows.append(" | ".join(row_cells))
            if table_rows:
                full_text.append("\n[TABLE DATA]:\n" + "\n".join(table_rows))
                
        return {
            "text": "\n\n".join(full_text),
            "is_scanned": False
        }


docx_parser = DocxParser()
