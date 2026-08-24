from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    item_code: Optional[str] = Field(default=None, description="Item code / SKU or HSN/SAC code")
    description: str = Field(..., description="Item or service description")
    hsn_sac: Optional[str] = Field(default=None, description="HSN/SAC tax code")
    quantity: float = Field(default=1.0, description="Quantity")
    unit: Optional[str] = Field(default="PCS", description="Unit of measurement (e.g. PCS, KGS, BOX, NOS)")
    unit_price: float = Field(..., description="Rate / Unit price")
    discount_pct: Optional[float] = Field(default=0.0, description="Discount percentage")
    tax_rate_pct: Optional[float] = Field(default=0.0, description="GST / Tax percentage (e.g. 18.0)")
    tax_amount: Optional[float] = Field(default=0.0, description="Calculated tax amount for line item")
    total_amount: float = Field(..., description="Total line item amount")


class VendorInfo(BaseModel):
    name: str = Field(..., description="Vendor or Supplier legal company name")
    gstin_tax_id: Optional[str] = Field(default=None, description="GSTIN / VAT / Tax ID number")
    address: Optional[str] = Field(default=None, description="Vendor business address")
    email: Optional[str] = Field(default=None, description="Vendor contact email")
    phone: Optional[str] = Field(default=None, description="Vendor contact phone number")


class CustomerInfo(BaseModel):
    name: Optional[str] = Field(default=None, description="Buyer / Bill-To customer name")
    gstin_tax_id: Optional[str] = Field(default=None, description="Buyer GSTIN / Tax ID")
    address: Optional[str] = Field(default=None, description="Buyer billing / shipping address")


class TaxBreakdown(BaseModel):
    cgst: Optional[float] = Field(default=0.0, description="Central GST amount")
    sgst: Optional[float] = Field(default=0.0, description="State GST amount")
    igst: Optional[float] = Field(default=0.0, description="Integrated GST amount")
    other_taxes: Optional[float] = Field(default=0.0, description="Cess or other taxes")
    total_tax: float = Field(default=0.0, description="Sum total of all taxes")


class InvoiceSchema(BaseModel):
    doc_type: str = Field(default="purchase_invoice", description="Type: purchase_invoice, purchase_order, sales_order, delivery_note, expense_receipt")
    invoice_number: str = Field(..., description="Invoice / Bill / PO Number")
    invoice_date: Optional[str] = Field(default=None, description="Invoice date in YYYY-MM-DD format")
    due_date: Optional[str] = Field(default=None, description="Payment due date in YYYY-MM-DD format")
    po_number: Optional[str] = Field(default=None, description="Purchase Order reference number")
    currency: str = Field(default="INR", description="Currency code (e.g. INR, USD, EUR)")
    vendor: VendorInfo = Field(..., description="Vendor / Supplier details")
    customer: Optional[CustomerInfo] = Field(default=None, description="Customer / Buyer details")
    items: List[LineItem] = Field(default_factory=list, description="List of itemized invoice lines")
    subtotal: float = Field(default=0.0, description="Taxable amount / subtotal before taxes")
    taxes: TaxBreakdown = Field(default_factory=TaxBreakdown, description="Tax breakdown summary")
    round_off: Optional[float] = Field(default=0.0, description="Round off adjustment amount")
    grand_total: float = Field(..., description="Final payable grand total")
    notes: Optional[str] = Field(default=None, description="Terms, bank details, or extra invoice notes")
    confidence_score: float = Field(default=1.0, description="AI extraction confidence score (0.0 to 1.0)")
