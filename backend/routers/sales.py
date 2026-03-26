from fastapi import APIRouter, HTTPException
from database import supabase
from pydantic import BaseModel
from typing import List, Optional
import uuid, datetime

router = APIRouter()

class SaleItem(BaseModel):
    product_id: str
    quantity: int
    unit_price: float
    discount: float = 0.0

class Sale(BaseModel):
    customer_name: Optional[str]
    customer_phone: Optional[str]
    items: List[SaleItem]
    payment_method: str = "cash"
    discount: float = 0.0
    tax_percent: float = 18.0  # GST

@router.post("/")
def create_sale(sale: Sale):
    # Validate stock
    for item in sale.items:
        product = supabase.table("products").select("stock_quantity, name").eq("id", item.product_id).execute().data[0]
        if product["stock_quantity"] < item.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for {product['name']}")

    subtotal = sum((i.unit_price * i.quantity) - i.discount for i in sale.items)
    tax = round(subtotal * sale.tax_percent / 100, 2)
    total = subtotal - sale.discount + tax
    invoice_number = f"INV-{datetime.datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"

    sale_record = supabase.table("sales").insert({
        "invoice_number": invoice_number,
        "customer_name": sale.customer_name,
        "customer_phone": sale.customer_phone,
        "subtotal": subtotal,
        "discount": sale.discount,
        "tax": tax,
        "total": total,
        "payment_method": sale.payment_method,
        "status": "completed"
    }).execute().data[0]

    # Insert line items and deduct stock
    sale_items = [{"sale_id": sale_record["id"], **i.dict()} for i in sale.items]
    supabase.table("sale_items").insert(sale_items).execute()
    for item in sale.items:
        product = supabase.table("products").select("stock_quantity").eq("id", item.product_id).execute().data[0]
        supabase.table("products").update({"stock_quantity": product["stock_quantity"] - item.quantity}).eq("id", item.product_id).execute()

    return {"sale": sale_record, "invoice_number": invoice_number}

@router.get("/")
def get_sales(limit: int = 50):
    return supabase.table("sales").select("*, sale_items(*, products(name))").order("created_at", desc=True).limit(limit).execute().data

@router.get("/dashboard")
def dashboard_stats():
    sales = supabase.table("sales").select("total, created_at").execute().data
    today = datetime.date.today().isoformat()
    today_sales = [s for s in sales if s["created_at"][:10] == today]
    return {
        "today_revenue": sum(s["total"] for s in today_sales),
        "today_transactions": len(today_sales),
        "total_revenue": sum(s["total"] for s in sales),
        "total_transactions": len(sales)
    }