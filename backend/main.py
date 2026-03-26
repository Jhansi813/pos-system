from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import inventory, procurement, sales

app = FastAPI(title="POS System API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(inventory.router, prefix="/inventory", tags=["Inventory"])
app.include_router(procurement.router, prefix="/procurement", tags=["Procurement"])
app.include_router(sales.router, prefix="/sales", tags=["Sales"])