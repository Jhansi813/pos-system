from fastapi import APIRouter, HTTPException
from database import supabase
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class Product(BaseModel):
    name: str
    sku: str
    category: Optional[str]
    unit_price: float
    cost_price: Optional[float]
    stock_quantity: int = 0
    reorder_level: int = 10
    supplier_id: Optional[str]

@router.get("/products")
def get_products():
    res = supabase.table("products").select("*, suppliers(name)").execute()
    return res.data

@router.post("/products")
def create_product(product: Product):
    res = supabase.table("products").insert(product.dict()).execute()
    return res.data[0]

@router.put("/products/{product_id}")
def update_product(product_id: str, product: Product):
    res = supabase.table("products").update(product.dict()).eq("id", product_id).execute()
    return res.data[0]

@router.delete("/products/{product_id}")
def delete_product(product_id: str):
    supabase.table("products").delete().eq("id", product_id).execute()
    return {"message": "Product deleted"}

@router.get("/low-stock")
def low_stock_alerts():
    # Returns products where quantity is at or below reorder level
    res = supabase.rpc("get_low_stock_products").execute()
    # Alternatively: filter in Python
    all_products = supabase.table("products").select("*").execute().data
    return [p for p in all_products if p["stock_quantity"] <= p["reorder_level"]]

class StockAdjustment(BaseModel):
    product_id: str
    adjustment_type: str  # 'addition' or 'reduction'
    quantity: int
    reason: str

@router.post("/adjust-stock")
def adjust_stock(adj: StockAdjustment):
    product = supabase.table("products").select("stock_quantity").eq("id", adj.product_id).execute().data[0]
    current = product["stock_quantity"]
    new_qty = current + adj.quantity if adj.adjustment_type == "addition" else current - adj.quantity
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Stock cannot go below zero")
    supabase.table("products").update({"stock_quantity": new_qty}).eq("id", adj.product_id).execute()
    supabase.table("stock_adjustments").insert(adj.dict()).execute()
    return {"new_quantity": new_qty}