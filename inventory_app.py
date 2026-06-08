from fastapi import FastAPI
from database.connection import Base, engine

from models.master_data import Item
from models.organisation import Department
from models.security import User, Role
from models.stock_request import StockRequest, StockRequestItem
from models.stock_movement import StockMovement
from models.approval_log import ApprovalLog
from routes.inventory import router as inventory_router
from routes.organisation import router as organisation_router
from routes.stock_requests import router as stock_request_router
from routes.reports import router as reports_router
from routes.security import router as security_router
from fastapi.middleware.cors import CORSMiddleware
from models.stock_adjustment import StockAdjustment

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="OpsFlow Platform",
    description="Cloud-based inventory, stock request, approvals and reporting system",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174",
    "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(inventory_router)
app.include_router(organisation_router)
app.include_router(stock_request_router)
app.include_router(reports_router)
app.include_router(security_router)

@app.get("/")
def home():
    return {
        "message": "OpsFlow Platform is running",
        "status": "success"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }