import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import fitz  # PyMuPDF


class PDFParser:
    """Extracts text and renders high-resolution page images from PDF files."""
    
    @staticmethod
    def parse_pdf(file_path: str) -> Dict[str, Any]:
        doc = fitz.open(file_path)
        full_text = []
        page_images = []
        is_scanned = True
        total_pages = len(doc)
        
        for page_num in range(total_pages):
            page = doc[page_num]
            text = page.get_text("text").strip()
            
            if len(text) > 50:
                is_scanned = False
                
            full_text.append(f"--- PAGE {page_num + 1} ---\n" + text)
            
            # Render first page as high-res PNG for preview / Vision LLM
            if page_num == 0 or is_scanned:
                pix = page.get_pixmap(dpi=200)
                img_bytes = pix.tobytes("png")
                page_images.append(img_bytes)
                
        doc.close()
        
        return {
            "text": "\n\n".join(full_text),
            "is_scanned": is_scanned,
            "page_count": total_pages,
            "preview_image_bytes": page_images[0] if page_images else None,
            "all_page_images": page_images
        }


pdf_parser = PDFParser()
