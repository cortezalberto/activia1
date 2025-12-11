from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional
import jwt
import os
import logging

logger = logging.getLogger(__name__)

# Configuración de seguridad - CRITICAL: SECRET_KEY from environment
_DEFAULT_SECRET_KEY = "your-secret-key-change-this-in-production-12345"
SECRET_KEY = os.getenv("JWT_SECRET_KEY", _DEFAULT_SECRET_KEY)

# Validación en producción: no permitir clave por defecto
_is_production = os.getenv("ENVIRONMENT", "development").lower() == "production"
if _is_production and SECRET_KEY == _DEFAULT_SECRET_KEY:
    raise ValueError(
        "CRITICAL: JWT_SECRET_KEY not configured in production environment!\n"
        "Generate a secure key with: python -c 'import secrets; print(secrets.token_urlsafe(32))'\n"
        "Then set JWT_SECRET_KEY environment variable."
    )
elif SECRET_KEY == _DEFAULT_SECRET_KEY:
    logger.warning(
        "⚠️  Using default SECRET_KEY - NOT secure for production!\n"
        "Set JWT_SECRET_KEY in your .env file."
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7))  # 7 días default

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica si la contraseña coincide con el hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Genera el hash de una contraseña"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Crea un token JWT"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """Decodifica y valida un token JWT"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.JWTError:
        return None
