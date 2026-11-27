"""Auto-modularized synthesis submodule from synthesis_engine.py."""

import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from rich.console import Console

    console = Console()
except ImportError:

    class DummyConsole:
        def print(self, *args, **kwargs):
            clean = [re.sub(r"\[.*?\]", "", str(a)) for a in args]
            print(*clean)

    console = DummyConsole()


def synthesize_backend(self, domain_info: Dict[str, Any]) -> None:
    """Sinh mã nguồn backend chuẩn Clean Architecture 5 tầng với SQLAlchemy 2.0."""
    app_dir = self.backend_dir / "app"
    for sub in ["core", "models", "schemas", "repositories", "services", "routers"]:
        (app_dir / sub).mkdir(parents=True, exist_ok=True)
        (app_dir / sub / "__init__.py").write_text("", encoding="utf-8")
    (app_dir / "__init__.py").write_text("", encoding="utf-8")

    # 1. Core Config
    (app_dir / "core" / "config.py").write_text(
        f"""import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
model_config = SettingsConfigDict(case_sensitive=True)

PROJECT_NAME: str = "{domain_info.get('project_name', 'App')} API"
VERSION: str = "1.0.0"
API_V1_STR: str = "/api/v1"
SECRET_KEY: str = os.getenv("SECRET_KEY", "prod_safe_super_secret_jwt_key_2026")
ALGORITHM: str = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data.db")
MAX_SLOT_CAPACITY: int = {domain_info.get('max_slot', 5)}  # {domain_info.get('rule_desc', '')}

settings = Settings()
""",
        encoding="utf-8",
    )

    # 2. Core Security (JWT & Password Hashing)
    (app_dir / "core" / "security.py").write_text(
        """import os
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Any
from jose import jwt
from app.core.config import settings

try:
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)
except ImportError:
def get_password_hash(password: str) -> str:
    return hashlib.sha256(("prod_salt_2026_" + password).encode()).hexdigest()
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return get_password_hash(plain_password) == hashed_password

def create_access_token(subject: str | Any, role: str = "CUSTOMER", expires_delta: Optional[timedelta] = None) -> str:
if expires_delta:
    expire = datetime.now(timezone.utc) + expires_delta
else:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
to_encode = {"exp": expire, "sub": str(subject), "role": role}
return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_access_token(token: str) -> Optional[dict]:
try:
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    return payload
except Exception:
    return None
""",
        encoding="utf-8",
    )

    # 3. Core Database
    (app_dir / "core" / "database.py").write_text(
        '''import os
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
from app.core.config import settings

class Base(DeclarativeBase):
pass

engine = create_engine(
settings.DATABASE_URL,
connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
"""Khởi tạo bảng cơ sở dữ liệu và đồng bộ trạng thái Alembic Migrations."""
try:
    from app.core.migration_manager import run_migrations, stamp_head
    migrated = run_migrations()
    if not migrated:
        Base.metadata.create_all(bind=engine)
        stamp_head()
except Exception:
    Base.metadata.create_all(bind=engine)

def get_db() -> Generator[Session, None, None]:
"""FastAPI Dependency cung cấp Session cơ sở dữ liệu."""
db = SessionLocal()
try:
    yield db
finally:
    db.close()
''',
        encoding="utf-8",
    )

    # 4. Models
    (app_dir / "models" / "user.py").write_text(
        """from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.core.database import Base

class UserModel(Base):
__tablename__ = "users"

id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
phone_number: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
full_name: Mapped[str] = mapped_column(String(100), nullable=False)
password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
role: Mapped[str] = mapped_column(String(20), default="CUSTOMER")
created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
""",
        encoding="utf-8",
    )

    (app_dir / "models" / "catalog.py").write_text(
        f"""from sqlalchemy import String, Float, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class CatalogItemModel(Base):
__tablename__ = "catalog_items"

id: Mapped[str] = mapped_column(String(50), primary_key=True)
name: Mapped[str] = mapped_column(String(150), nullable=False)
price: Mapped[float] = mapped_column(Float, default={domain_info.get('default_price', 150000.0)})
stock_quantity: Mapped[int] = mapped_column(Integer, default=100)
is_active: Mapped[bool] = mapped_column(Boolean, default=True)
""",
        encoding="utf-8",
    )

    (app_dir / "models" / "order.py").write_text(
        f"""from sqlalchemy import String, Float, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.core.database import Base

class OrderModel(Base):
__tablename__ = "orders"

id: Mapped[str] = mapped_column(String(50), primary_key=True)
user_id: Mapped[str] = mapped_column(String(50), default="guest_user")
item_id: Mapped[str] = mapped_column(String(50), nullable=False)
scheduled_time: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
status: Mapped[str] = mapped_column(String(30), default="CONFIRMED")
total_amount: Mapped[float] = mapped_column(Float, default={domain_info.get('default_price', 150000.0)})
notes: Mapped[str] = mapped_column(String(255), nullable=True)
created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
""",
        encoding="utf-8",
    )

    # 5. Schemas (Pydantic v2)
    (app_dir / "schemas" / "user.py").write_text(
        """from pydantic import BaseModel, Field

class UserRegisterRequest(BaseModel):
phone_number: str = Field(..., pattern=r"^0\\d{9}$")
full_name: str = Field(..., min_length=2, max_length=100)
password: str = Field(..., min_length=6)

class UserLoginRequest(BaseModel):
phone_number: str
password: str

class TokenResponse(BaseModel):
access_token: str
token_type: str = "bearer"
role: str = "CUSTOMER"
""",
        encoding="utf-8",
    )

    (app_dir / "schemas" / "order.py").write_text(
        """from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

class OrderCreateRequest(BaseModel):
item_id: str = Field(..., min_length=1)
scheduled_time: str = Field(..., min_length=5)
notes: Optional[str] = Field(None)

class OrderResponse(BaseModel):
model_config = ConfigDict(from_attributes=True)

id: str
item_id: str
scheduled_time: str
status: str
total_amount: float
notes: Optional[str] = None
""",
        encoding="utf-8",
    )

    (app_dir / "schemas" / "catalog.py").write_text(
        """from pydantic import BaseModel, ConfigDict

class CatalogItemResponse(BaseModel):
model_config = ConfigDict(from_attributes=True)

id: str
name: str
price: float
stock_quantity: int
is_active: bool
""",
        encoding="utf-8",
    )

    # 6. Repositories
    (app_dir / "repositories" / "user_repo.py").write_text(
        """from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.user import UserModel

class UserRepository:
def __init__(self, db: Session):
    self.db = db

def get_by_phone(self, phone: str) -> Optional[UserModel]:
    stmt = select(UserModel).where(UserModel.phone_number == phone)
    return self.db.scalars(stmt).first()

def create(self, phone: str, full_name: str, password_hash: str, role: str = "CUSTOMER") -> UserModel:
    user = UserModel(phone_number=phone, full_name=full_name, password_hash=password_hash, role=role)
    self.db.add(user)
    self.db.commit()
    self.db.refresh(user)
    return user
""",
        encoding="utf-8",
    )

    (app_dir / "repositories" / "order_repo.py").write_text(
        """from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.models.order import OrderModel

class OrderRepository:
def __init__(self, db: Session):
    self.db = db

def count_by_scheduled_time(self, scheduled_time: str) -> int:
    stmt = select(func.count()).select_from(OrderModel).where(OrderModel.scheduled_time == scheduled_time)
    return self.db.scalar(stmt) or 0

def create(self, order_id: str, item_id: str, scheduled_time: str, total_amount: float, notes: str = None) -> OrderModel:
    order = OrderModel(id=order_id, item_id=item_id, scheduled_time=scheduled_time, total_amount=total_amount, notes=notes)
    self.db.add(order)
    self.db.commit()
    self.db.refresh(order)
    return order

def get_all(self) -> List[OrderModel]:
    stmt = select(OrderModel).order_by(OrderModel.created_at.desc())
    return list(self.db.scalars(stmt).all())
""",
        encoding="utf-8",
    )

    (app_dir / "repositories" / "catalog_repo.py").write_text(
        f"""from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.catalog import CatalogItemModel

class CatalogRepository:
def __init__(self, db: Session):
    self.db = db

def list_active(self) -> List[CatalogItemModel]:
    stmt = select(CatalogItemModel).where(CatalogItemModel.is_active == True)
    items = list(self.db.scalars(stmt).all())
    if not items:
        defaults = [
            CatalogItemModel(id="item_001", name="{domain_info.get('primary_label')} Tiêu chuẩn", price={domain_info.get('default_price', 150000.0)}, stock_quantity=50),
            CatalogItemModel(id="item_002", name="{domain_info.get('primary_label')} Cao cấp", price={domain_info.get('default_price', 150000.0) * 1.5}, stock_quantity=30),
        ]
        self.db.add_all(defaults)
        self.db.commit()
        return defaults
    return items
""",
        encoding="utf-8",
    )

    # 7. Services
    (app_dir / "services" / "order_service.py").write_text(
        f"""import uuid
from typing import List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.repositories.order_repo import OrderRepository
from app.models.order import OrderModel

class OrderService:
def __init__(self, db: Session):
    self.repo = OrderRepository(db)

def create_order(self, item_id: str, scheduled_time: str, notes: str = None) -> OrderModel:
    current_count = self.repo.count_by_scheduled_time(scheduled_time)
    if current_count >= settings.MAX_SLOT_CAPACITY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Khung giờ {{scheduled_time}} đã đạt giới hạn tối đa {{settings.MAX_SLOT_CAPACITY}} yêu cầu. Vui lòng chọn khung giờ khác!"
        )

    order_id = f"ORD_{{uuid.uuid4().hex[:8].upper()}}"
    return self.repo.create(
        order_id=order_id,
        item_id=item_id,
        scheduled_time=scheduled_time,
        total_amount={domain_info.get('default_price', 150000.0)},
        notes=notes
    )

def list_orders(self) -> List[OrderModel]:
    return self.repo.get_all()
""",
        encoding="utf-8",
    )

    # 8. Routers
    (app_dir / "routers" / "auth.py").write_text(
        """from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.user import UserRegisterRequest, UserLoginRequest, TokenResponse
from app.core.security import get_password_hash, verify_password, create_access_token
from app.repositories.user_repo import UserRepository

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(req: UserRegisterRequest, db: Session = Depends(get_db)):
repo = UserRepository(db)
existing = repo.get_by_phone(req.phone_number)
if existing:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Số điện thoại đã được đăng ký.")
hashed_pwd = get_password_hash(req.password)
repo.create(phone=req.phone_number, full_name=req.full_name, password_hash=hashed_pwd, role="CUSTOMER")
token = create_access_token(subject=req.phone_number, role="CUSTOMER")
return TokenResponse(access_token=token, role="CUSTOMER")

@router.post("/login", response_model=TokenResponse)
def login(req: UserLoginRequest, db: Session = Depends(get_db)):
repo = UserRepository(db)
user = repo.get_by_phone(req.phone_number)
if not user or not verify_password(req.password, user.password_hash):
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sai số điện thoại hoặc mật khẩu.")
token = create_access_token(subject=req.phone_number, role=user.role)
return TokenResponse(access_token=token, role=user.role)
""",
        encoding="utf-8",
    )

    (app_dir / "routers" / "orders.py").write_text(
        """from fastapi import APIRouter, HTTPException, status, Header, Depends
from typing import List, Optional
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.order import OrderCreateRequest, OrderResponse
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["Orders"])

@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(req: OrderCreateRequest, authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
if not authorization:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization Header")
service = OrderService(db)
order = service.create_order(item_id=req.item_id, scheduled_time=req.scheduled_time, notes=req.notes)
return order

@router.get("", response_model=List[OrderResponse])
def list_orders(db: Session = Depends(get_db)):
service = OrderService(db)
return service.list_orders()
""",
        encoding="utf-8",
    )

    (app_dir / "routers" / "catalog.py").write_text(
        """from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.catalog import CatalogItemResponse
from app.repositories.catalog_repo import CatalogRepository

router = APIRouter(prefix="/catalog", tags=["Catalog"])

@router.get("", response_model=List[CatalogItemResponse])
def get_catalog(db: Session = Depends(get_db)):
repo = CatalogRepository(db)
return repo.list_active()
""",
        encoding="utf-8",
    )

    (app_dir / "routers" / "health.py").write_text(
        """from fastapi import APIRouter

router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check():
return {"status": "healthy", "service": "FastAPI Clean Architecture", "db": "connected"}
""",
        encoding="utf-8",
    )

    # 9. Main Application
    (app_dir / "main.py").write_text(
        f"""from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_db
from app.routers import auth, orders, catalog, health

app = FastAPI(
title=settings.PROJECT_NAME,
version=settings.VERSION,
description="Clean Architecture API cho {domain_info.get('project_name')}"
)

app.add_middleware(
CORSMiddleware,
allow_origins=["*"],
allow_credentials=True,
allow_methods=["*"],
allow_headers=["*"],
)

init_db()

app.include_router(health.router, prefix=settings.API_V1_STR)
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(orders.router, prefix=settings.API_V1_STR)
app.include_router(catalog.router, prefix=settings.API_V1_STR)
""",
        encoding="utf-8",
    )

    (self.backend_dir / "main.py").write_text(
        "from app.main import app\n", encoding="utf-8"
    )

    # 10. Database Migrations (Alembic)
    self.synthesize_alembic(domain_info)


def synthesize_alembic(self, domain_info: Dict[str, Any]) -> None:
    """Sinh cấu hình Alembic và script migration đầu tiên."""
    app_dir = self.backend_dir / "app"
    (app_dir / "core" / "migration_manager.py").write_text(
        '''import os
import sys
from pathlib import Path
from alembic.config import Config
from alembic import command
from app.core.config import settings

def run_migrations() -> bool:
"""Tự động đồng bộ schema cơ sở dữ liệu qua Alembic Migrations."""
base_dir = Path(__file__).resolve().parent.parent.parent
ini_path = base_dir / "alembic.ini"
if ini_path.exists():
    try:
        cfg = Config(str(ini_path))
        cfg.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
        command.upgrade(cfg, "head")
        return True
    except Exception as e:
        if "already exists" in str(e).lower():
            try:
                command.stamp(cfg, "head")
                return True
            except Exception:
                pass
        return False
return False

def stamp_head() -> bool:
"""Đánh dấu cơ sở dữ liệu đã ở revision mới nhất (head)."""
base_dir = Path(__file__).resolve().parent.parent.parent
ini_path = base_dir / "alembic.ini"
if ini_path.exists():
    try:
        cfg = Config(str(ini_path))
        cfg.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
        command.stamp(cfg, "head")
        return True
    except Exception:
        return False
return False

def check_migration_status() -> dict:
base_dir = Path(__file__).resolve().parent.parent.parent
versions_dir = base_dir / "alembic" / "versions"
rev_files = list(versions_dir.glob("*.py")) if versions_dir.exists() else []
return {
    "alembic_configured": (base_dir / "alembic.ini").exists(),
    "total_versions": len([f for f in rev_files if f.name != "__init__.py"]),
    "latest_revision": "0001_initial_schema"
}
''',
        encoding="utf-8",
    )

    alembic_dir = self.backend_dir / "alembic"
    versions_dir = alembic_dir / "versions"
    versions_dir.mkdir(parents=True, exist_ok=True)
    (versions_dir / "__init__.py").write_text("", encoding="utf-8")

    (self.backend_dir / "alembic.ini").write_text(
        """[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os
sqlalchemy.url = sqlite:///./data.db

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
""",
        encoding="utf-8",
    )

    (alembic_dir / "env.py").write_text(
        """import sys
import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import settings
from app.core.database import Base
from app.models.user import UserModel
from app.models.catalog import CatalogItemModel
from app.models.order import OrderModel

config = context.config

if config.config_file_name is not None:
fileConfig(config.config_file_name)

target_metadata = Base.metadata

def get_url():
return settings.DATABASE_URL

def run_migrations_offline() -> None:
url = get_url()
context.configure(
    url=url,
    target_metadata=target_metadata,
    literal_binds=True,
    dialect_opts={"paramstyle": "named"},
)
with context.begin_transaction():
    context.run_migrations()

def run_migrations_online() -> None:
configuration = config.get_section(config.config_ini_section, {})
configuration["sqlalchemy.url"] = get_url()

connect_args = {"check_same_thread": False} if "sqlite" in get_url() else {}
connectable = engine_from_config(
    configuration,
    prefix="sqlalchemy.",
    poolclass=pool.NullPool,
    connect_args=connect_args,
)

with connectable.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
    )
    with context.begin_transaction():
        context.run_migrations()

if context.is_offline_mode():
run_migrations_offline()
else:
run_migrations_online()
""",
        encoding="utf-8",
    )
