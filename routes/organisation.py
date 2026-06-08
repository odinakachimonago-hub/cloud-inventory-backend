from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.connection import get_db
from models.organisation import Department

router = APIRouter(
    prefix="/organisation",
    tags=["Organisation"]
)


@router.post("/departments")
def create_department(
    department_name: str,
    department_type: str,
    db: Session = Depends(get_db)
):
    new_department = Department(
        department_name=department_name,
        department_type=department_type
    )

    db.add(new_department)
    db.commit()
    db.refresh(new_department)

    return {
        "message": "Department created successfully",
        "department": new_department
    }


@router.get("/departments")
def get_departments(db: Session = Depends(get_db)):
    departments = db.query(Department).all()
    return departments