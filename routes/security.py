from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.connection import get_db
from models.security import User, Role


router = APIRouter(
    prefix="/security",
    tags=["Security"]
)


@router.post("/roles")
def create_role(
    role_name: str,
    db: Session = Depends(get_db)
):
    new_role = Role(
        role_name=role_name
    )

    db.add(new_role)
    db.commit()
    db.refresh(new_role)

    return {
        "message": "Role created successfully",
        "role": new_role
    }


@router.get("/roles")
def get_roles(db: Session = Depends(get_db)):
    return db.query(Role).all()


@router.post("/users")
def create_user(
    first_name: str,
    last_name: str,
    email: str,
    role_name: str,
    department_name: str,
    db: Session = Depends(get_db)
):
    new_user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        role_name=role_name,
        department_name=department_name
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User created successfully",
        "user": new_user
    }


@router.get("/users")
def get_users(db: Session = Depends(get_db)):
    return db.query(User).all()