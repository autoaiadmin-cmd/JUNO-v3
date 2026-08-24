from datetime import datetime
import difflib
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("juno.correlation_engine")


class CorrelationEngine:
    """
    Source-to-Target Cross-Correlation Engine.
    Matches text typed or pasted by a human operator into ERP/Accounting controls
    with its original origin and representation in the Source Document (PDF/Order/Email/Image).
    """

    def find_best_source_match(
        self,
        typed_text: str,
        source_text_blocks: List[str],
        control_info: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Finds the highest-confidence source document field corresponding to the typed text.
        Returns:
            - source_value: original text found in document
            - inferred_field_name: candidate parameter key (e.g. record.invoice_number)
            - match_type: exact | substring | date_transform | numeric_transform | tax_split | fuzzy
            - transform_rule: FormatDate | CleanCurrency | ExtractNumber | None
            - confidence: float (0.0 to 1.0)
        """
        clean_typed = typed_text.strip()
        if not clean_typed or len(clean_typed) < 1:
            return None

        # 1. Exact & Case-Insensitive Match
        for block in source_text_blocks:
            clean_block = block.strip()
            if clean_typed.lower() == clean_block.lower():
                inferred_key = self._infer_field_key_from_context(clean_typed, clean_block, control_info)
                return {
                    "source_value": clean_block,
                    "inferred_field_name": inferred_key,
                    "match_type": "exact",
                    "transform_rule": None,
                    "confidence": 0.99
                }

        # 2. Substring Match in Document (e.g., typed 'APEX-8891' within 'Invoice No: APEX-8891')
        for block in source_text_blocks:
            clean_block = block.strip()
            if clean_typed.lower() in clean_block.lower():
                inferred_key = self._infer_field_key_from_context(clean_typed, clean_block, control_info)
                return {
                    "source_value": clean_block,
                    "inferred_field_name": inferred_key,
                    "match_type": "substring",
                    "transform_rule": "ExtractSubstring",
                    "confidence": 0.94
                }

        # 3. Date Normalization Match (e.g. typed '2026-08-15' vs source '15/08/2026' or '15-Aug-2026')
        date_match = self._match_dates(clean_typed, source_text_blocks, control_info)
        if date_match:
            return date_match

        # 4. Numeric & Currency Transform Match (e.g. typed '14500.00' vs source 'Rs. 14,500.00' or '₹ 14,500')
        numeric_match = self._match_numeric(clean_typed, source_text_blocks, control_info)
        if numeric_match:
            return numeric_match

        # 5. Fuzzy Match (Whole block and sub-phrase token sliding matching)
        best_ratio = 0.0
        best_block = None
        typed_len = len(clean_typed)

        for block in source_text_blocks:
            clean_block = block.strip()
            # A: Full block ratio
            ratio = difflib.SequenceMatcher(None, clean_typed.lower(), clean_block.lower()).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best_block = clean_block

            # B: Sub-phrase sliding window if block is longer than typed text
            if len(clean_block) > typed_len:
                words = clean_block.split()
                # Test sliding n-gram windows
                for n in range(1, len(words) + 1):
                    for i in range(len(words) - n + 1):
                        sub_phrase = " ".join(words[i:i+n])
                        sub_ratio = difflib.SequenceMatcher(None, clean_typed.lower(), sub_phrase.lower()).ratio()
                        if sub_ratio > best_ratio:
                            best_ratio = sub_ratio
                            best_block = clean_block

        if best_ratio >= 0.75 and best_block:
            inferred_key = self._infer_field_key_from_context(clean_typed, best_block, control_info)
            return {
                "source_value": best_block,
                "inferred_field_name": inferred_key,
                "match_type": "fuzzy",
                "transform_rule": "FuzzyMatch",
                "confidence": round(best_ratio * 0.92, 2)
            }

        return None

    def _match_dates(
        self,
        typed_text: str,
        source_blocks: List[str],
        control_info: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        typed_date = self._parse_date_to_iso(typed_text)
        if not typed_date:
            return None

        for block in source_blocks:
            block_date = self._parse_date_to_iso(block)
            if block_date and block_date == typed_date:
                inferred_key = self._infer_field_key_from_context(typed_text, block, control_info, default_key="record.date")
                return {
                    "source_value": block.strip(),
                    "inferred_field_name": inferred_key,
                    "match_type": "date_transform",
                    "transform_rule": "FormatDate(source, 'YYYY-MM-DD')",
                    "confidence": 0.97
                }
        return None

    def _match_numeric(
        self,
        typed_text: str,
        source_blocks: List[str],
        control_info: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        clean_num_str = re.sub(r"[^\d.]", "", typed_text)
        if not clean_num_str or clean_num_str == ".":
            return None

        try:
            typed_float = float(clean_num_str)
        except ValueError:
            return None

        for block in source_blocks:
            numbers = re.findall(r"\d+(?:[.,]\d+)?", block)
            for n in numbers:
                clean_n = n.replace(",", "")
                try:
                    src_float = float(clean_n)
                    if abs(src_float - typed_float) < 0.01:
                        key = self._infer_numeric_field_key(typed_text, control_info)
                        return {
                            "source_value": block.strip(),
                            "inferred_field_name": key,
                            "match_type": "numeric_transform",
                            "transform_rule": "CleanCurrency(source)",
                            "confidence": 0.95
                        }
                    if abs((src_float / 2.0) - typed_float) < 0.01:
                        return {
                            "source_value": block.strip(),
                            "inferred_field_name": "record.cgst_or_sgst",
                            "match_type": "tax_split",
                            "transform_rule": "CalculateTaxSplit(source, 0.5)",
                            "confidence": 0.92
                        }
                except ValueError:
                    pass
        return None

    def _parse_date_to_iso(self, text: str) -> Optional[str]:
        clean = text.strip()
        month_map = {
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
            "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12
        }

        m = re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", clean)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1 <= mo <= 12 and 1 <= d <= 31:
                return f"{y:04d}-{mo:02d}-{d:02d}"

        m = re.search(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", clean)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1 <= mo <= 12 and 1 <= d <= 31:
                return f"{y:04d}-{mo:02d}-{d:02d}"

        m = re.search(r"(\d{1,2})[- ]([A-Za-z]{3,9})[- ](\d{4})", clean)
        if m:
            d = int(m.group(1))
            m_str = m.group(2)[:3].lower()
            y = int(m.group(3))
            if m_str in month_map and 1 <= d <= 31:
                return f"{y:04d}-{month_map[m_str]:02d}-{d:02d}"

        return None

    def _infer_numeric_field_key(self, typed: str, control_info: Optional[Dict[str, Any]]) -> str:
        if control_info:
            name = (control_info.get("name") or control_info.get("automation_id") or "").lower()
            if "qty" in name or "quantity" in name or "units" in name or "pcs" in name:
                return "record.quantity"
            if "rate" in name or "price" in name or "unitprice" in name:
                return "record.unit_price"
            if "subtotal" in name or "basic" in name:
                return "record.subtotal"
            if "tax" in name or "gst" in name or "vat" in name:
                return "record.tax_amount"
            if "total" in name or "grand" in name or "net" in name or "amt" in name:
                return "record.grand_total"
            if "disc" in name:
                return "record.discount"

        if "." in typed:
            return "record.amount"
        return "record.quantity"

    def _infer_field_key_from_context(
        self,
        typed: str,
        source_block: str,
        control_info: Optional[Dict[str, Any]],
        default_key: str = "record.field_value"
    ) -> str:
        if control_info:
            c_name = (control_info.get("name") or control_info.get("automation_id") or "").lower()
            if any(k in c_name for k in ["inv", "bill", "order", "no", "number", "voucherno"]):
                return "record.invoice_number"
            if "date" in c_name:
                return "record.invoice_date"
            if any(k in c_name for k in ["vendor", "party", "cust", "supplier", "account", "name"]):
                return "record.vendor_name"
            if any(k in c_name for k in ["gst", "tax", "tin", "pan", "vat"]):
                return "record.gstin_tax_id"
            if any(k in c_name for k in ["total", "grand", "amount", "net"]):
                return "record.grand_total"
            if any(k in c_name for k in ["subtotal", "taxable"]):
                return "record.subtotal"
            if any(k in c_name for k in ["item", "desc", "product", "particulars"]):
                return "record.item_description"
            if any(k in c_name for k in ["qty", "quantity"]):
                return "record.quantity"
            if any(k in c_name for k in ["rate", "price"]):
                return "record.unit_price"

        if re.match(r"^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}$", typed.upper()):
            return "record.gstin_tax_id"
        if re.match(r"^[A-Za-z0-9_\-#/]{3,25}$", typed) and any(c.isdigit() for c in typed) and any(c.isalpha() for c in typed):
            return "record.invoice_number"
        if re.search(r"\d{4}[-/]\d{2}[-/]\d{2}", typed) or re.search(r"\d{2}[-/]\d{2}[-/]\d{4}", typed):
            return "record.invoice_date"

        return default_key

    def cross_correlate_entry(
        self,
        source_elements: List[str],
        target_actions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Cross-correlate all typed target actions against source document text elements."""
        correlations = []
        for action in target_actions:
            typed_val = action.get("typed_value")
            if typed_val and action.get("type") == "type_text":
                match = self.find_best_source_match(
                    typed_text=typed_val,
                    source_text_blocks=source_elements or [],
                    control_info=action.get("target")
                )
                if match:
                    action["correlation"] = match
                    correlations.append(match)
        return correlations


correlation_engine = CorrelationEngine()
