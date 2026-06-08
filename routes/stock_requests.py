
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime

from database.connection import get_db
from models.stock_request import StockRequest, StockRequestItem
from models.master_data import Item
from models.stock_movement import StockMovement
from models.approval_log import ApprovalLog

from services.permissions import (
    can_approve_stock,
    can_release_stock,
    can_receive_stock,
    can_reject_stock
)


router = APIRouter(
    prefix="/stock-requests",
    tags=["Stock Requests"]
)


@router.post("/")
def create_stock_request(
    request_code: str,
    requesting_department: str,
    requested_by: str,
    item_code: str,
    item_name: str,
    quantity_requested: float,
    unit_of_measure: str,
    reason: str = None,
    db: Session = Depends(get_db)
):
    new_request = StockRequest(
        request_code=request_code,
        requesting_department=requesting_department,
        requested_by=requested_by,
        reason=reason,
        status="PENDING",
        created_at=datetime.utcnow()
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    request_item = StockRequestItem(
        request_id=new_request.id,
        item_code=item_code,
        item_name=item_name,
        quantity_requested=quantity_requested,
        quantity_approved=0,
        unit_of_measure=unit_of_measure,
        status="PENDING"
    )

    db.add(request_item)
    db.commit()
    db.refresh(request_item)

    return {
        "message": "Stock request created successfully",
        "request": new_request,
        "item": request_item
    }


@router.get("/")
def get_stock_requests(db: Session = Depends(get_db)):
    requests = db.query(StockRequest).all()

    results = []

    for request in requests:
        items = db.query(StockRequestItem).filter(
            StockRequestItem.request_id == request.id
        ).all()

        results.append({
            "id": request.id,
            "request_code": request.request_code,
            "requesting_department": request.requesting_department,
            "requested_by": request.requested_by,
            "status": request.status,
            "reason": request.reason,
            "created_at": request.created_at,
            "approved_by": request.approved_by,
            "approved_at": request.approved_at,
            "released_by": request.released_by,
            "released_at": request.released_at,
            "received_by": request.received_by,
            "received_at": request.received_at,
            "items": [
                {
                    "id": item.id,
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "quantity_requested": item.quantity_requested,
                    "quantity_approved": item.quantity_approved,
                    "unit_of_measure": item.unit_of_measure,
                    "status": item.status,
                }
                for item in items
            ],
        })

    return results

@router.put("/{request_code}/approve")
def approve_stock_request(
    request_code: str,
    approved_by: str,
    approver_role: str,
    quantity_approved: float,
    comment: str = None,
    db: Session = Depends(get_db)
):
    if not can_approve_stock(approver_role):
        return {"error": "You do not have permission to approve stock requests"}
def release_stock_request(
    request_code: str,
    released_by: str,
    releaser_role: str,
    db: Session = Depends(get_db)
):
    if not can_release_stock(releaser_role):
        return {"error": "You do not have permission to release stock"}
def release_stock_request(
    request_code: str,
    released_by: str,
    releaser_role: str,
    db: Session = Depends(get_db)
):
    if not can_release_stock(releaser_role):
        return {"error": "You do not have permission to release stock"}
def reject_stock_request(
    request_code: str,
    rejected_by: str,
    rejecter_role: str,
    comment: str,
    db: Session = Depends(get_db)
):
    if not can_reject_stock(rejecter_role):
        return {"error": "You do not have permission to reject stock requests"}
    
    stock_request = db.query(StockRequest).filter(
        StockRequest.request_code == request_code
    ).first()

    if not stock_request:
        return {"error": "Stock request not found"}

    request_item = db.query(StockRequestItem).filter(
        StockRequestItem.request_id == stock_request.id
    ).first()

    if not request_item:
        return {"error": "Stock request item not found"}

    stock_request.status = "APPROVED"
    stock_request.approved_by = approved_by
    stock_request.approved_at = datetime.utcnow()

    request_item.quantity_approved = quantity_approved
    request_item.status = "APPROVED"

    log = ApprovalLog(
        reference_type="STOCK_REQUEST",
        reference_code=request_code,
        action="APPROVED",
        performed_by=approved_by,
        comment=comment or "Stock request approved"
    )

    db.add(log)
    db.commit()

    return {
        "message": "Stock request approved successfully",
        "request_code": request_code,
        "approved_by": approved_by,
        "quantity_approved": quantity_approved
    }


@router.put("/{request_code}/release")
def release_stock_request(
    request_code: str,
    released_by: str,
    db: Session = Depends(get_db)
):
    stock_request = db.query(StockRequest).filter(
        StockRequest.request_code == request_code
    ).first()

    if not stock_request:
        return {"error": "Stock request not found"}

    if stock_request.status != "APPROVED":
        return {"error": "Only approved requests can be released"}

    request_item = db.query(StockRequestItem).filter(
        StockRequestItem.request_id == stock_request.id
    ).first()

    if not request_item:
        return {"error": "Stock request item not found"}

    item = db.query(Item).filter(
        Item.item_code == request_item.item_code
    ).first()

    if not item:
        return {"error": "Item not found in inventory"}

    if item.current_stock < request_item.quantity_approved:
        return {"error": "Not enough stock available"}

    item.current_stock = item.current_stock - request_item.quantity_approved

    stock_request.status = "RELEASED"
    stock_request.released_by = released_by
    stock_request.released_at = datetime.utcnow()

    movement = StockMovement(
        movement_type="RELEASE",
        item_code=item.item_code,
        item_name=item.item_name,
        quantity=request_item.quantity_approved,
        unit_of_measure=item.unit_of_measure,
        from_location="STORES",
        to_location=stock_request.requesting_department,
        reference_type="STOCK_REQUEST",
        reference_code=request_code,
        created_by=released_by
    )

    log = ApprovalLog(
        reference_type="STOCK_REQUEST",
        reference_code=request_code,
        action="RELEASED",
        performed_by=released_by,
        comment="Stock released to requesting department"
    )

    db.add(movement)
    db.add(log)
    db.commit()

    return {
        "message": "Stock released successfully",
        "request_code": request_code,
        "released_by": released_by,
        "remaining_stock": item.current_stock
    }
@router.put("/{request_code}/receive")
def receive_stock_request(
    request_code: str,
    received_by: str,
    comment: str = None,
    db: Session = Depends(get_db)
):
    stock_request = db.query(StockRequest).filter(
        StockRequest.request_code == request_code
    ).first()

    if not stock_request:
        return {"error": "Stock request not found"}

    if stock_request.status != "RELEASED":
        return {"error": "Only released requests can be received"}

    stock_request.status = "RECEIVED"
    stock_request.received_by = received_by
    stock_request.received_at = datetime.utcnow()

    log = ApprovalLog(
        reference_type="STOCK_REQUEST",
        reference_code=request_code,
        action="RECEIVED",
        performed_by=received_by,
        comment=comment or "Stock received by requesting department"
    )

    db.add(log)
    db.commit()

    return {
        "message": "Stock received successfully",
        "request_code": request_code,
        "received_by": received_by,
        "status": "RECEIVED"
    }
@router.put("/{request_code}/reject")
def reject_stock_request(
    request_code: str,
    rejected_by: str,
    comment: str,
    db: Session = Depends(get_db)
):
    stock_request = db.query(StockRequest).filter(
        StockRequest.request_code == request_code
    ).first()

    if not stock_request:
        return {"error": "Stock request not found"}

    if stock_request.status not in ["PENDING", "APPROVED"]:
        return {"error": "Only pending or approved requests can be rejected"}

    request_item = db.query(StockRequestItem).filter(
        StockRequestItem.request_id == stock_request.id
    ).first()

    stock_request.status = "REJECTED"

    if request_item:
        request_item.status = "REJECTED"

    log = ApprovalLog(
        reference_type="STOCK_REQUEST",
        reference_code=request_code,
        action="REJECTED",
        performed_by=rejected_by,
        comment=comment
    )

    db.add(log)
    db.commit()

    return {
        "message": "Stock request rejected successfully",
        "request_code": request_code,
        "rejected_by": rejected_by,
        "status": "REJECTED"
    }
@router.get("/{request_code}/audit-log")
def get_request_audit_log(
    request_code: str,
    db: Session = Depends(get_db)
):
    logs = db.query(ApprovalLog).filter(
        ApprovalLog.reference_code == request_code
    ).all()

    return logs


@router.get("/{request_code}/movements")
def get_request_stock_movements(
    request_code: str,
    db: Session = Depends(get_db)
):
    movements = db.query(StockMovement).filter(
        StockMovement.reference_code == request_code
    ).all()

    return movements