from fastapi import APIRouter, HTTPException
from database import supabase
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

class POItem(BaseModel):
    product_id: str
    quantity: int
    unit_cost: float

class PurchaseOrder(BaseModel):
    supplier_id: str
    notes: Optional[str]
    items: List[POItem]

@router.get("/suppliers")
def get_suppliers():
    return supabase.table("suppliers").select("*").execute().data

@router.post("/suppliers")
def create_supplier(data: dict):
    return supabase.table("suppliers").insert(data).execute().data[0]

@router.get("/orders")
def get_orders():
    return supabase.table("purchase_orders").select("*, suppliers(name), po_items(*, products(name))").execute().data

@router.post("/orders")
def create_order(order: PurchaseOrder):
    total = sum(i.quantity * i.unit_cost for i in order.items)
    po = supabase.table("purchase_orders").insert({
        "supplier_id": order.supplier_id,
        "notes": order.notes,
        "total_amount": total,
        "status": "pending"
    }).execute().data[0]
    items = [{"po_id": po["id"], **i.dict()} for i in order.items]
    supabase.table("po_items").insert(items).execute()
    return po

@router.put("/orders/{po_id}/approve")
def approve_order(po_id: str):
    return supabase.table("purchase_orders").update({"status": "approved"}).eq("id", po_id).execute().data[0]

@router.put("/orders/{po_id}/receive")
def receive_order(po_id: str):
    # Mark as received and update stock
    po_items = supabase.table("po_items").select("*").eq("po_id", po_id).execute().data
    for item in po_items:
        product = supabase.table("products").select("stock_quantity").eq("id", item["product_id"]).execute().data[0]
        new_qty = product["stock_quantity"] + item["quantity"]
        supabase.table("products").update({"stock_quantity": new_qty, "cost_price": item["unit_cost"]}).eq("id", item["product_id"]).execute()
    supabase.table("purchase_orders").update({"status": "received"}).eq("id", po_id).execute()
    return {"message": "Order received and stock updated"}