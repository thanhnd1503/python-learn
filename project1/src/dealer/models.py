"""Bảng của Project 1: khách hàng, xe, hồ sơ (email/báo giá/hợp đồng cần trích xuất).

Mỗi class là một bảng. Mỗi thuộc tính khai báo bằng `Mapped[...]` là một cột:
- `Mapped[str]` là NOT NULL, `Mapped[str | None]` cho phép NULL.
- `mapped_column(...)` thêm chi tiết: kiểu SQL, unique, default, khóa ngoại...
"""

import enum
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    MetaData,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Quy tắc đặt tên constraint. Không có nó, PostgreSQL tự đặt tên, và Alembic không
# biết tên đó để xóa/sửa constraint ở các migration sau.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Gốc của mọi model. `Base.metadata` chứa mô tả mọi bảng, Alembic đọc nó để so với DB."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def _created_at() -> Mapped[datetime]:
    # server_default: DB tự điền giờ hiện tại, kể cả khi insert bằng SQL tay.
    # timezone=True → kiểu TIMESTAMPTZ: lưu thời điểm tuyệt đối, không lệch múi giờ.
    return mapped_column(DateTime(timezone=True), server_default=func.now())


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(20), unique=True)
    email: Mapped[str | None] = mapped_column(String(320), unique=True)
    created_at: Mapped[datetime] = _created_at()

    # Không phải cột: SQLAlchemy dùng khóa ngoại documents.customer_id để nối.
    # lazy="raise": truy cập mà chưa nạp sẵn thì báo lỗi ngay (xem Lý thuyết trong ticket).
    documents: Mapped[list["Document"]] = relationship(back_populates="customer", lazy="raise")

    def __repr__(self) -> str:
        return f"Customer(id={self.id!r}, full_name={self.full_name!r})"


class Car(Base):
    __tablename__ = "cars"
    __table_args__ = (
        CheckConstraint("price_vnd > 0", name="price_positive"),
        CheckConstraint("year BETWEEN 1990 AND 2100", name="year_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    vin: Mapped[str] = mapped_column(String(17), unique=True)  # số khung, 17 ký tự
    brand: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(100))
    year: Mapped[int] = mapped_column(SmallInteger)
    # Tiền là số nguyên VND, không dùng float (đã ghi trong "Để sau" từ tuần 2).
    price_vnd: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = _created_at()

    documents: Mapped[list["Document"]] = relationship(back_populates="car", lazy="raise")

    def __repr__(self) -> str:
        return f"Car(id={self.id!r}, vin={self.vin!r})"


class DocumentKind(enum.StrEnum):
    EMAIL = "email"
    QUOTE = "quote"  # báo giá
    CONTRACT = "contract"  # hợp đồng


class DocumentStatus(enum.StrEnum):
    PENDING = "pending"  # chưa trích xuất
    EXTRACTED = "extracted"  # LLM đã trích xong, dữ liệu trong `extracted`
    FAILED = "failed"  # trích xuất lỗi, lý do trong `error`


def _pg_enum(cls: type[enum.StrEnum], name: str) -> Enum:
    # values_callable: lưu giá trị ("quote"), không lưu tên ("QUOTE").
    return Enum(cls, name=name, values_callable=lambda e: [m.value for m in e])


class Document(Base):
    """Một hồ sơ gốc. Khách và xe để trống cho tới khi LLM trích xuất (tuần 6–7)."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[DocumentKind] = mapped_column(_pg_enum(DocumentKind, "document_kind"))
    status: Mapped[DocumentStatus] = mapped_column(
        _pg_enum(DocumentStatus, "document_status"), default=DocumentStatus.PENDING
    )
    raw_text: Mapped[str] = mapped_column(Text)
    # JSONB: JSON lưu dạng nhị phân, truy vấn và đánh index bên trong được (riêng PostgreSQL).
    extracted: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)

    # ondelete="RESTRICT": không cho xóa khách/xe khi còn hồ sơ trỏ tới (hồ sơ là chứng từ).
    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    car_id: Mapped[int | None] = mapped_column(
        ForeignKey("cars.id", ondelete="RESTRICT"), index=True
    )
    created_at: Mapped[datetime] = _created_at()

    customer: Mapped[Customer | None] = relationship(back_populates="documents", lazy="raise")
    car: Mapped[Car | None] = relationship(back_populates="documents", lazy="raise")

    def __repr__(self) -> str:
        return f"Document(id={self.id!r}, kind={self.kind!r}, status={self.status!r})"
