from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.connection import get_db
from models.master_data import Item
from models.stock_request import StockRequest
from models.stock_movement import StockMovement
from models.approval_log import ApprovalLog


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


@router.get("/inventory-summary")
def inventory_summary(db: Session = Depends(get_db)):
    items = db.query(Item).all()

    total_items = len(items)
    total_stock_value = sum(
        (item.current_stock or 0) * (item.cost_per_unit or 0)
        for item in items
    )

    low_stock_items = [
        item for item in items
        if item.current_stock <= item.minimum_stock
    ]

    return {
        "total_items": total_items,
        "total_stock_value": total_stock_value,
        "low_stock_count": len(low_stock_items),
        "low_stock_items": low_stock_items
    }


@router.get("/request-summary")
def request_summary(db: Session = Depends(get_db)):
    requests = db.query(StockRequest).all()

    return {
        "total_requests": len(requests),
        "pending": len([r for r in requests if r.status == "PENDING"]),
        "approved": len([r for r in requests if r.status == "APPROVED"]),
        "rejected": len([r for r in requests if r.status == "REJECTED"]),
        "released": len([r for r in requests if r.status == "RELEASED"]),
        "received": len([r for r in requests if r.status == "RECEIVED"]),
    }


@router.get("/stock-movement-summary")
def stock_movement_summary(db: Session = Depends(get_db)):
    movements = db.query(StockMovement).all()

    total_released_quantity = sum(
        movement.quantity for movement in movements
        if movement.movement_type == "RELEASE"
    )

    return {
        "total_movements": len(movements),
        "total_released_quantity": total_released_quantity,
        "movements": movements
    }


@router.get("/approval-summary")
def approval_summary(db: Session = Depends(get_db)):
    logs = db.query(ApprovalLog).all()

    return {
        "total_approval_actions": len(logs),
        "approved": len([l for l in logs if l.action == "APPROVED"]),
        "rejected": len([l for l in logs if l.action == "REJECTED"]),
        "released": len([l for l in logs if l.action == "RELEASED"]),
        "received": len([l for l in logs if l.action == "RECEIVED"]),
        "logs": logs
    }
from datetime import datetime, timedelta


@router.get("/weekly-summary")
def weekly_summary(db: Session = Depends(get_db)):
    today = datetime.utcnow()
    week_start = today - timedelta(days=7)

    requests = db.query(StockRequest).filter(
        StockRequest.created_at >= week_start
    ).all()

    movements = db.query(StockMovement).filter(
        StockMovement.created_at >= week_start
    ).all()

    approvals = db.query(ApprovalLog).filter(
        ApprovalLog.created_at >= week_start
    ).all()

    total_released_quantity = sum(
        movement.quantity for movement in movements
        if movement.movement_type == "RELEASE"
    )

    return {
        "report_name": "Weekly Operations Report",
        "period_start": week_start,
        "period_end": today,
        "total_requests": len(requests),
        "pending_requests": len([r for r in requests if r.status == "PENDING"]),
        "approved_requests": len([r for r in requests if r.status == "APPROVED"]),
        "rejected_requests": len([r for r in requests if r.status == "REJECTED"]),
        "released_requests": len([r for r in requests if r.status == "RELEASED"]),
        "received_requests": len([r for r in requests if r.status == "RECEIVED"]),
        "total_stock_movements": len(movements),
        "total_released_quantity": total_released_quantity,
        "total_approval_actions": len(approvals)
    }