# backend/app/routers/users.py

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ..core import database
from ..crud import user as user_crud
from ..models import schemas
from ..core.security import require_admin

router = APIRouter(
    prefix="/api/users",
    tags=["Users"],
    dependencies=[Depends(require_admin)],
)

# === User Management Endpoints ===


@router.get("/", response_model=List[schemas.User])
def get_all_users(db: Session = Depends(database.get_db)):
    """
    Retrieves a list of all users in the system.
    Requires admin privileges.
    """
    return user_crud.get_users(db)


@router.post("/", response_model=schemas.User, status_code=status.HTTP_201_CREATED)
def create_new_user(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    """
    Creates a new user.
    Requires admin privileges.
    Checks for existing user by GWID or email.
    """
    db_user_by_gwid = user_crud.get_user_by_gwid(db, gwid=user.gwid)
    if db_user_by_gwid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User with GWID {user.gwid} already exists.",
        )

    db_user_by_email = user_crud.get_user_by_email(db, email=user.email)
    if db_user_by_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email {user.email} already registered.",
        )

    return user_crud.create_user(db=db, user=user)


@router.put("/{user_gwid}", response_model=schemas.User)
def update_existing_user(
    user_gwid: str,
    user_update: schemas.UserUpdate,
    db: Session = Depends(database.get_db),
):
    """
    Updates a user's information by their GWID.
    Requires admin privileges.
    """
    db_user = user_crud.get_user_by_gwid(db, gwid=user_gwid)
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    return user_crud.update_user(db=db, user_gwid=user_gwid, user_update=user_update)


@router.delete("/{user_gwid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_existing_user(user_gwid: str, db: Session = Depends(database.get_db)):
    """
    Deletes a user by their GWID.
    Requires admin privileges.
    """
    success = user_crud.delete_user(db, gwid=user_gwid)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return None
