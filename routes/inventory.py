from fastapi import UploadFile, File
import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from models.stock_movement import StockMovement
from models.goods_receipt import GoodsReceipt
from models.stock_adjustment import StockAdjustment
from models.stock_transfer import StockTransfer


from database.connection import get_db
from models.master_data import Item

router = APIRouter(
    prefix="/inventory",
    tags=["Inventory"]
)


@router.post("/items")
def create_item(
    item_code: str,
    item_name: str,
    item_type: str,
    unit_of_measure: str,
    current_stock: float = 0,
    minimum_stock: float = 0,
    cost_per_unit: float = 0,
    db: Session = Depends(get_db)
):
    existing_item = db.query(Item).filter(Item.item_code == item_code).first()

    if existing_item:
        raise HTTPException(
            status_code=400,
            detail=f"Item code {item_code} already exists"
        )

    new_item = Item(
        item_code=item_code,
        item_name=item_name,
        item_type=item_type,
        unit_of_measure=unit_of_measure,
        current_stock=current_stock,
        minimum_stock=minimum_stock,
        cost_per_unit=cost_per_unit
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
        return {
            "message": "Item created successfully",
            "item": new_item
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Item could not be saved. Check item code is unique."
        )


@router.get("/items")
def get_items(db: Session = Depends(get_db)):
    return db.query(Item).all()

@router.get("/stock-movements")
def get_stock_movements(db: Session = Depends(get_db)):
    return db.query(StockMovement).all()

@router.post("/items/bulk-upload")
async def bulk_upload_items(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported"
        )

    content = await file.read()
    decoded = content.decode("utf-8")
    reader = csv.DictReader(io.StringIO(decoded))

    created_items = []
    skipped_items = []
    failed_rows = []

    required_columns = [
        "item_code",
        "item_name",
        "item_type",
        "unit_of_measure",
        "current_stock",
        "minimum_stock",
        "cost_per_unit",
    ]

    for column in required_columns:
        if column not in reader.fieldnames:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required column: {column}"
            )

    for row_number, row in enumerate(reader, start=2):
        try:
            existing_item = db.query(Item).filter(
                Item.item_code == row["item_code"]
            ).first()

            if existing_item:
                skipped_items.append({
                    "row": row_number,
                    "item_code": row["item_code"],
                    "reason": "Item code already exists"
                })
                continue

            new_item = Item(
                item_code=row["item_code"],
                item_name=row["item_name"],
                item_type=row["item_type"],
                unit_of_measure=row["unit_of_measure"],
                current_stock=float(row["current_stock"] or 0),
                minimum_stock=float(row["minimum_stock"] or 0),
                cost_per_unit=float(row["cost_per_unit"] or 0),
            )

            db.add(new_item)
            created_items.append(row["item_code"])

        except Exception as error:
            failed_rows.append({
                "row": row_number,
                "item_code": row.get("item_code"),
                "error": str(error)
            })

    db.commit()

    return {
        "message": "Bulk upload completed",
        "created_count": len(created_items),
        "skipped_count": len(skipped_items),
        "failed_count": len(failed_rows),
        "created_items": created_items,
        "skipped_items": skipped_items,
        "failed_rows": failed_rows
    }
@router.post("/goods-receipt")
def create_goods_receipt(
    receipt_code: str,
    item_code: str,
    quantity_received: float,
    created_by: str,
    supplier_name: str = None,
    db: Session = Depends(get_db)
):
    item = db.query(Item).filter(Item.item_code == item_code).first()

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    existing_receipt = db.query(GoodsReceipt).filter(
        GoodsReceipt.receipt_code == receipt_code
    ).first()

    if existing_receipt:
        raise HTTPException(
            status_code=400,
            detail=f"Receipt code {receipt_code} already exists"
        )

    receipt = GoodsReceipt(
        receipt_code=receipt_code,
        item_code=item.item_code,
        item_name=item.item_name,
        quantity_received=quantity_received,
        unit_of_measure=item.unit_of_measure,
        supplier_name=supplier_name,
        status="PENDING_APPROVAL",
        created_by=created_by
    )

    db.add(receipt)
    db.commit()
    db.refresh(receipt)

    return {
        "message": "Goods receipt created and awaiting approval",
        "receipt": receipt
    }
@router.put("/goods-receipt/{receipt_code}/approve")
def approve_goods_receipt(
    receipt_code: str,
    approved_by: str,
    db: Session = Depends(get_db)
):
    receipt = db.query(GoodsReceipt).filter(
        GoodsReceipt.receipt_code == receipt_code
    ).first()

    if not receipt:
        raise HTTPException(status_code=404, detail="Goods receipt not found")

    if receipt.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Only pending receipts can be approved"
        )

    item = db.query(Item).filter(Item.item_code == receipt.item_code).first()

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    item.current_stock = item.current_stock + receipt.quantity_received

    receipt.status = "APPROVED"
    receipt.approved_by = approved_by
    receipt.approved_at = datetime.utcnow()

    movement = StockMovement(
        movement_type="GOODS_RECEIPT",
        item_code=item.item_code,
        item_name=item.item_name,
        quantity=receipt.quantity_received,
        unit_of_measure=item.unit_of_measure,
        from_location=receipt.supplier_name or "SUPPLIER",
        to_location="STORES",
        reference_type="GOODS_RECEIPT",
        reference_code=receipt.receipt_code,
        created_by=approved_by
    )

    db.add(movement)
    db.commit()

    return {
        "message": "Goods receipt approved and stock updated",
        "receipt_code": receipt.receipt_code,
        "new_stock_balance": item.current_stock
    }
@router.get("/goods-receipts")
def get_goods_receipts(db: Session = Depends(get_db)):
    return db.query(GoodsReceipt).all()

@router.post("/stock-adjustment")
def create_stock_adjustment(
    adjustment_code: str,
    item_code: str,
    adjustment_quantity: float,
    reason: str,
    created_by: str,
    db: Session = Depends(get_db)
):
    item = db.query(Item).filter(Item.item_code == item_code).first()

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    existing_adjustment = db.query(StockAdjustment).filter(
        StockAdjustment.adjustment_code == adjustment_code
    ).first()

    if existing_adjustment:
        raise HTTPException(
            status_code=400,
            detail=f"Adjustment code {adjustment_code} already exists"
        )

    adjustment = StockAdjustment(
        adjustment_code=adjustment_code,
        item_code=item.item_code,
        item_name=item.item_name,
        adjustment_quantity=adjustment_quantity,
        unit_of_measure=item.unit_of_measure,
        reason=reason,
        status="PENDING_APPROVAL",
        created_by=created_by
    )

    db.add(adjustment)
    db.commit()
    db.refresh(adjustment)

    return {
        "message": "Stock adjustment created and awaiting approval",
        "adjustment": adjustment
    }
@router.put("/stock-adjustment/{adjustment_code}/approve")
def approve_stock_adjustment(
    adjustment_code: str,
    approved_by: str,
    db: Session = Depends(get_db)
):
    adjustment = db.query(StockAdjustment).filter(
        StockAdjustment.adjustment_code == adjustment_code
    ).first()

    if not adjustment:
        raise HTTPException(status_code=404, detail="Stock adjustment not found")

    if adjustment.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Only pending adjustments can be approved"
        )

    item = db.query(Item).filter(Item.item_code == adjustment.item_code).first()

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    item.current_stock = item.current_stock + adjustment.adjustment_quantity

    adjustment.status = "APPROVED"
    adjustment.approved_by = approved_by
    adjustment.approved_at = datetime.utcnow()

    movement = StockMovement(
        movement_type="STOCK_ADJUSTMENT",
        item_code=item.item_code,
        item_name=item.item_name,
        quantity=adjustment.adjustment_quantity,
        unit_of_measure=item.unit_of_measure,
        from_location="SYSTEM",
        to_location="STORES",
        reference_type="STOCK_ADJUSTMENT",
        reference_code=adjustment.adjustment_code,
        created_by=approved_by
    )

    db.add(movement)
    db.commit()

    return {
        "message": "Stock adjustment approved and stock balance updated",
        "adjustment_code": adjustment.adjustment_code,
        "new_stock_balance": item.current_stock
    }
@router.get("/stock-adjustments")
def get_stock_adjustments(db: Session = Depends(get_db)):
    return db.query(StockAdjustment).all()

@router.post("/stock-transfer")
def create_stock_transfer(
    transfer_code: str,
    item_code: str,
    quantity: float,
    from_location: str,
    to_location: str,
    created_by: str,
    reason: str = None,
    db: Session = Depends(get_db)
):
    item = db.query(Item).filter(Item.item_code == item_code).first()

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    existing_transfer = db.query(StockTransfer).filter(
        StockTransfer.transfer_code == transfer_code
    ).first()

    if existing_transfer:
        raise HTTPException(
            status_code=400,
            detail=f"Transfer code {transfer_code} already exists"
        )

    transfer = StockTransfer(
        transfer_code=transfer_code,
        item_code=item.item_code,
        item_name=item.item_name,
        quantity=quantity,
        unit_of_measure=item.unit_of_measure,
        from_location=from_location,
        to_location=to_location,
        status="PENDING_APPROVAL",
        created_by=created_by,
        reason=reason
    )

    db.add(transfer)
    db.commit()
    db.refresh(transfer)

    return {
        "message": "Stock transfer created and awaiting approval",
        "transfer": transfer
    }
@router.put("/stock-transfer/{transfer_code}/approve")
def approve_stock_transfer(
    transfer_code: str,
    approved_by: str,
    db: Session = Depends(get_db)
):
    transfer = db.query(StockTransfer).filter(
        StockTransfer.transfer_code == transfer_code
    ).first()

    if not transfer:
        raise HTTPException(status_code=404, detail="Stock transfer not found")

    if transfer.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Only pending transfers can be approved"
        )

    transfer.status = "APPROVED"
    transfer.approved_by = approved_by
    transfer.approved_at = datetime.utcnow()

    movement = StockMovement(
        movement_type="STOCK_TRANSFER",
        item_code=transfer.item_code,
        item_name=transfer.item_name,
        quantity=transfer.quantity,
        unit_of_measure=transfer.unit_of_measure,
        from_location=transfer.from_location,
        to_location=transfer.to_location,
        reference_type="STOCK_TRANSFER",
        reference_code=transfer.transfer_code,
        created_by=approved_by
    )

    db.add(movement)
    db.commit()

    return {
        "message": "Stock transfer approved and movement recorded",
        "transfer_code": transfer.transfer_code
    }
@router.get("/stock-transfers")
def get_stock_transfers(db: Session = Depends(get_db)):
    return db.query(StockTransfer).all()

@router.put("/goods-receipt/{receipt_code}/reject")
def reject_goods_receipt(
    receipt_code: str,
    rejected_by: str,
    comment: str = None,
    db: Session = Depends(get_db)
):
    receipt = db.query(GoodsReceipt).filter(
        GoodsReceipt.receipt_code == receipt_code
    ).first()

    if not receipt:
        raise HTTPException(status_code=404, detail="Goods receipt not found")

    if receipt.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Only pending receipts can be rejected"
        )

    receipt.status = "REJECTED"
    receipt.rejected_by = rejected_by
    receipt.rejected_at = datetime.utcnow()
    receipt.comment = comment

    db.commit()

    return {
        "message": "Goods receipt rejected",
        "receipt_code": receipt.receipt_code
    }
@router.put("/stock-adjustment/{adjustment_code}/reject")
def reject_stock_adjustment(
    adjustment_code: str,
    rejected_by: str,
    db: Session = Depends(get_db)
):
    adjustment = db.query(StockAdjustment).filter(
        StockAdjustment.adjustment_code == adjustment_code
    ).first()

    if not adjustment:
        raise HTTPException(status_code=404, detail="Stock adjustment not found")

    if adjustment.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Only pending adjustments can be rejected"
        )

    adjustment.status = "REJECTED"
    adjustment.rejected_by = rejected_by
    adjustment.rejected_at = datetime.utcnow()

    db.commit()

    return {
        "message": "Stock adjustment rejected",
        "adjustment_code": adjustment.adjustment_code
    }
@router.put("/stock-transfer/{transfer_code}/reject")
def reject_stock_transfer(
    transfer_code: str,
    rejected_by: str,
    db: Session = Depends(get_db)
):
    transfer = db.query(StockTransfer).filter(
        StockTransfer.transfer_code == transfer_code
    ).first()

    if not transfer:
        raise HTTPException(status_code=404, detail="Stock transfer not found")

    if transfer.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail="Only pending transfers can be rejected"
        )

    transfer.status = "REJECTED"
    transfer.rejected_by = rejected_by
    transfer.rejected_at = datetime.utcnow()

    db.commit()

    return {
        "message": "Stock transfer rejected",
        "transfer_code": transfer.transfer_code
    }
@router.post("/stock-issue")
def issue_stock(
    issue_code: str,
    item_code: str,
    quantity_issued: float,
    issued_to: str,
    issued_by: str,
    reason: str = None,
    db: Session = Depends(get_db)
):
    item = db.query(Item).filter(Item.item_code == item_code).first()

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if item.current_stock < quantity_issued:
        raise HTTPException(status_code=400, detail="Not enough stock available")

    item.current_stock = item.current_stock - quantity_issued

    movement = StockMovement(
        movement_type="STOCK_ISSUE",
        item_code=item.item_code,
        item_name=item.item_name,
        quantity=quantity_issued,
        unit_of_measure=item.unit_of_measure,
        from_location="STORES",
        to_location=issued_to,
        reference_type="STOCK_ISSUE",
        reference_code=issue_code,
        created_by=issued_by
    )

    db.add(movement)
    db.commit()

    return {
        "message": "Stock issued successfully",
        "issue_code": issue_code,
        "new_stock_balance": item.current_stock
    }