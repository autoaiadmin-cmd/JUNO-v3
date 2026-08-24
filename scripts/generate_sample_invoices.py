import os
from pathlib import Path
import fitz  # PyMuPDF
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLES_DIR = BASE_DIR / "data" / "sample_documents"
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)


def create_sample_pdf():
    pdf_path = SAMPLES_DIR / "sample_purchase_invoice.pdf"
    doc = fitz.open()
    page = doc.new_page(width=595, height=842) # A4
    
    content = """
    TAX INVOICE / PURCHASE BILL
    ------------------------------------------------------------
    Vendor / Supplier: Apex Precision Bearings Ltd.
    GSTIN: 27AABCA1234F1Z5
    Address: 402 Industrial Estate, Phase II, Pune, MH 411018
    Contact: sales@apexbearings.example.com | +91 20 2712 3456
    
    Invoice No: APEX-2026-8891
    Invoice Date: 2026-08-15
    Due Date: 2026-09-15
    Payment Terms: Net 30 Days
    
    Bill To: Juno Enterprise Manufacturing Pvt Ltd
    Buyer GSTIN: 27XYZPA9876Q1Z2
    
    ------------------------------------------------------------------------------------------------------
    Item Description               | HSN   | Qty  | Unit | Rate (INR) | Tax % | Total (INR)
    ------------------------------------------------------------------------------------------------------
    1. Precision Ball Bearing 50mm | 8482  | 10.0 | PCS  | 450.00     | 18%   | 4,500.00
    2. Heavy Duty Roller Bearing   | 8482  | 5.0  | PCS  | 850.00     | 18%   | 4,250.00
    3. Synthetic Lithium Grease 1kg| 2710  | 4.0  | CAN  | 350.00     | 18%   | 1,400.00
    ------------------------------------------------------------------------------------------------------
    
    Subtotal (Taxable Amount): ₹10,150.00
    CGST @ 9.0%: ₹913.50
    SGST @ 9.0%: ₹913.50
    Total GST Tax: ₹1,827.00
    ------------------------------------------------------------
    GRAND TOTAL PAYABLE: ₹11,977.00
    ------------------------------------------------------------
    
    Bank Name: HDFC Bank Ltd | A/C: 50200012345678 | IFSC: HDFC0001234
    Authorized Signatory: Apex Precision Bearings Ltd.
    """
    
    page.insert_text((40, 60), content, fontsize=10, fontname="Courier")
    doc.save(str(pdf_path))
    doc.close()
    print(f"Created sample PDF at: {pdf_path}")


def create_sample_csv():
    csv_path = SAMPLES_DIR / "sample_vendor_order.csv"
    data = {
        "Item_Code": ["BEAR-50", "BEAR-ROLLER", "GREASE-LITH"],
        "Description": ["Precision Ball Bearing 50mm", "Heavy Duty Roller Bearing", "Synthetic Lithium Grease 1kg"],
        "HSN": ["8482", "8482", "2710"],
        "Quantity": [10, 5, 4],
        "Unit": ["PCS", "PCS", "CAN"],
        "Unit_Price": [450.0, 850.0, 350.0],
        "Total_Amount": [4500.0, 4250.0, 1400.0]
    }
    df = pd.DataFrame(data)
    df.to_csv(str(csv_path), index=False)
    print(f"Created sample CSV at: {csv_path}")


def create_sample_image():
    img_path = SAMPLES_DIR / "sample_scanned_receipt.png"
    img = Image.new("RGB", (700, 500), color=(250, 250, 248))
    d = ImageDraw.Draw(img)
    
    lines = [
        "QUICK SUPPLIES STORE - CASH BILL",
        "GSTIN: 27AABCS9999M1Z9",
        "Bill No: QS-7712    Date: 2026-08-15",
        "---------------------------------------------",
        "1. Heavy Duty Drill Bits Set     x 2 = 1,200.00",
        "2. Safety Goggles ANSI Z87       x 5 =   750.00",
        "3. Industrial Duct Tape 50m      x 3 =   450.00",
        "---------------------------------------------",
        "Subtotal:                             2,400.00",
        "CGST 9% + SGST 9%:                      432.00",
        "GRAND TOTAL:                        INR 2,832.00"
    ]
    
    y = 30
    for line in lines:
        d.text((40, y), line, fill=(30, 30, 30))
        y += 35
        
    img.save(str(img_path))
    print(f"Created sample Image at: {img_path}")


if __name__ == "__main__":
    create_sample_pdf()
    create_sample_csv()
    create_sample_image()
