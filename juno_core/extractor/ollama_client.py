import base64
import json
import logging
import re
from typing import Any, Dict, List, Optional
import httpx
from juno_core.config import settings

logger = logging.getLogger("juno.ollama")

SYSTEM_INVOICE_PROMPT = """You are an expert AI accounting and ERP data extraction assistant.
Analyze the provided document (text, tables, or image) and extract all accounting data into a strict JSON object matching this schema:

{
  "doc_type": "purchase_invoice" (or "purchase_order", "sales_order", "delivery_note"),
  "invoice_number": "string (mandatory, invoice/bill number)",
  "invoice_date": "YYYY-MM-DD or string date",
  "due_date": "YYYY-MM-DD or null",
  "po_number": "string or null",
  "currency": "INR" (or USD, EUR, etc.),
  "vendor": {
    "name": "Vendor / Supplier legal name",
    "gstin_tax_id": "GSTIN / VAT ID or null",
    "address": "string or null",
    "email": "string or null",
    "phone": "string or null"
  },
  "customer": {
    "name": "Buyer company name or null",
    "gstin_tax_id": "Buyer GSTIN or null",
    "address": "Buyer address or null"
  },
  "items": [
    {
      "item_code": "SKU or HSN code or null",
      "description": "Item description",
      "hsn_sac": "HSN/SAC code or null",
      "quantity": 1.0,
      "unit": "PCS" (or KGS, NOS, BOX, etc.),
      "unit_price": 100.0,
      "discount_pct": 0.0,
      "tax_rate_pct": 18.0,
      "tax_amount": 18.0,
      "total_amount": 118.0
    }
  ],
  "subtotal": 100.0,
  "taxes": {
    "cgst": 9.0,
    "sgst": 9.0,
    "igst": 0.0,
    "other_taxes": 0.0,
    "total_tax": 18.0
  },
  "round_off": 0.0,
  "grand_total": 118.0,
  "notes": "string or null",
  "confidence_score": 0.95
}

CRITICAL RULES:
1. Return ONLY the valid JSON object inside ```json ``` markdown codeblocks or raw JSON.
2. DO NOT hallucinate line items; extract all line items present in the document.
3. Ensure numbers are valid floats/integers (not strings).
4. If taxes are split into CGST/SGST/IGST, categorize them accurately.
"""


class OllamaClient:
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        
    async def is_available(self) -> bool:
        """Check if Ollama server is running and accessible."""
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                return res.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> List[str]:
        """Fetch available models in Ollama."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    data = res.json()
                    return [m.get("name", "") for m in data.get("models", [])]
        except Exception as e:
            logger.warning(f"Failed to list Ollama models: {e}")
        return []

    async def extract_from_text(self, document_text: str, model: Optional[str] = None) -> Dict[str, Any]:
        """Extract structured invoice JSON from raw text using local LLM."""
        target_model = model or settings.ollama_text_model or settings.ollama_model
        prompt = f"{SYSTEM_INVOICE_PROMPT}\n\nDOCUMENT CONTENT TO EXTRACT:\n--------------------\n{document_text}\n--------------------"
        
        payload = {
            "model": target_model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.1,
                "top_p": 0.9
            }
        }
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            raw_text = data.get("response", "")
            return self._parse_json_response(raw_text)

    async def extract_from_image(self, image_bytes: bytes, model: Optional[str] = None, extra_context: str = "") -> Dict[str, Any]:
        """Extract structured invoice JSON from document image using Vision LLM (e.g. qwen2.5-vl / llama3.2-vision)."""
        target_model = model or settings.ollama_model
        b64_image = base64.b64encode(image_bytes).decode("utf-8")
        
        prompt = SYSTEM_INVOICE_PROMPT
        if extra_context:
            prompt += f"\n\nEXTRA CONTEXT / EXTRACTED TEXT:\n{extra_context}"
            
        payload = {
            "model": target_model,
            "prompt": prompt,
            "images": [b64_image],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.1
            }
        }
        
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            raw_text = data.get("response", "")
            return self._parse_json_response(raw_text)

    def _parse_json_response(self, raw_text: str) -> Dict[str, Any]:
        """Clean and parse JSON from LLM output."""
        cleaned = raw_text.strip()
        # Strip ```json ... ``` code fences if present
        if "```" in cleaned:
            match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
            if match:
                cleaned = match.group(1).strip()
                
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Try to locate the outermost curly braces
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1 and end > start:
                return json.loads(cleaned[start:end+1])
            raise ValueError(f"Failed to parse LLM response as JSON: {raw_text[:200]}...")


ollama_client = OllamaClient()
