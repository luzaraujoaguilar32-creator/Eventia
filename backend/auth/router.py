import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_pg_session, mongo_db
from backend.auth.security import hash_password, verify_password, create_access_token, get_current_user
from database.postgres.db import User, Role, Subscription
from backend.services.authorization import require_roles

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
    name_clean = data.name.strip()
    email_clean = data.email.lower().strip()

    if not name_clean:
        raise HTTPException(status_code=400, detail="El nombre completo es obligatorio")
    if not email_clean or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email_clean):
        raise HTTPException(status_code=400, detail="Ingresa un correo electrónico válido")
    if not data.password or len(data.password) < 4:
        raise HTTPException(status_code=400, detail="La contraseña debe tener al menos 4 caracteres")

    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    role_obj = db.query(Role).filter(Role.name == data.role).first()
    if not role_obj:
        raise HTTPException(status_code=400, detail="Rol inválido. Usa: client, staff o admin")

    new_user = User(
        name=name_clean,
        email=email_clean,
        password_hash=hash_password(data.password),
        role_id=role_obj.id,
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
            "role": role_obj.name,
        },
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
            "role": user.role.name,
        },
    }

class UpdateRoleRequest(BaseModel):
    user_id: str
    role: str


@router.get("/users")
def list_users_for_admin(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_pg_session),
):
    require_roles(current_user, {"admin"})
    users = db.query(User).all()
    return [
        {
            "id": str(u.id),
            "name": u.name,
            "email": u.email,
            "role": u.role.name if u.role else "client",
        }
        for u in users
    ]


@router.post("/users/role")
def update_user_role(
    payload: UpdateRoleRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_pg_session),
    
):
    require_roles(current_user, {"admin"})
    role_obj = db.query(Role).filter(Role.name == payload.role.strip()).first()
    if not role_obj:
        raise HTTPException(status_code=400, detail="Rol inválido. Usa: client, staff o admin")

    raw_uid = str(payload.user_id).strip()
    try:
        parsed_uid = uuid.UUID(raw_uid)
    except ValueError:
        try:
            parsed_uid = int(raw_uid)
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="ID de usuario inválido")

    target_user = db.query(User).filter(User.id == parsed_uid).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    

    target_user.role_id = role_obj.id
    db.commit()
    db.refresh(target_user)
    return {
        "message": "Rol actualizado",
        "user": {
            "id": str(target_user.id),
            "name": target_user.name,
            "email": target_user.email,
            "role": role_obj.name,
        },
    }

@router.get("/me")
def get_profile(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_pg_session),
):
    profile = dict(current_user)
    user_id_str = str(current_user.get("id", "")).strip()
    plan_val = "free"
    status_val = "active"

    try:
        uid_int = int(user_id_str)
        sub = db.query(Subscription).filter(Subscription.user_id == uid_int).first()
    except (ValueError, TypeError):
        sub = None

    if sub and sub.plan:
        plan_val = sub.plan
        status_val = sub.status or "active"
    elif user_id_str:
        mongo_sub = mongo_db["subscriptions"].find_one(
            {"user_id": user_id_str},
            {"_id": 0},
        )
        if mongo_sub and mongo_sub.get("plan_code"):
            plan_val = mongo_sub["plan_code"]
            status_val = mongo_sub.get("status", "active")

    profile["plan"] = plan_val
    profile["subscription_status"] = status_val
    return profile