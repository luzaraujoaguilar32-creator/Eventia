from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_pg_session
from backend.auth.security import hash_password, verify_password, create_access_token, get_current_user
from database.postgres.db import User, Role, Subscription

router = APIRouter(prefix="/auth", tags=["Autenticación"])

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str = "client"

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_pg_session)):
    email_clean = data.email.lower().strip()
    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    role_obj = db.query(Role).filter(Role.name == data.role).first()
    if not role_obj:
        raise HTTPException(status_code=400, detail="Rol inválido. Usa: client, staff o admin")

    new_user = User(
        name=data.name.strip(),
        email=email_clean,
        password_hash=hash_password(data.password),
        role_id=role_obj.id
    )
    db.add(new_user)
    db.flush()

    db.add(Subscription(user_id=new_user.id, plan="free", status="active"))
    db.commit()
    db.refresh(new_user)

    token = create_access_token(str(new_user.id), new_user.email, role_obj.name)
    return {
        "message": "Usuario registrado correctamente",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": str(new_user.id),
            "name": new_user.name,
            "email": new_user.email,
            "role": role_obj.name
        }
    }

@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_pg_session)):
    user = db.query(User).filter(User.email == data.email.lower().strip()).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Correo o contraseña incorrectos")

    token = create_access_token(str(user.id), user.email, user.role.name)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "role": user.role.name
        }
    }

@router.get("/me")
def get_profile(current_user: dict = Depends(get_current_user)):
    return current_user