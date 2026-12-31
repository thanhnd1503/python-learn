import pytest
from alembic import command
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from dealer.models import Car, Customer, Document, DocumentKind, DocumentStatus
from tests.conftest import alembic_config


def make_car(vin: str = "RLLV8CAR0RN000001", price_vnd: int = 1_200_000_000) -> Car:
    return Car(vin=vin, brand="VinFast", model="VF8", year=2026, price_vnd=price_vnd)


async def test_insert_and_load_relationships(session: AsyncSession) -> None:
    customer = Customer(full_name="Nguyễn Văn An", phone="0901234567")
    car = make_car()
    doc = Document(kind=DocumentKind.QUOTE, raw_text="Báo giá VF8...", customer=customer, car=car)
    session.add(doc)
    await session.commit()

    # Giá trị DB tự điền (id, created_at, status mặc định) có ngay sau commit.
    assert doc.id is not None
    assert doc.status is DocumentStatus.PENDING
    assert customer.created_at is not None

    loaded = await session.scalar(
        select(Customer).where(Customer.id == customer.id).options(selectinload(Customer.documents))
    )
    assert loaded is not None
    assert [d.kind for d in loaded.documents] == [DocumentKind.QUOTE]


async def test_relationship_not_loaded_raises_instead_of_hidden_query(
    session: AsyncSession,
) -> None:
    session.add(Customer(full_name="An", phone="0900000001"))
    await session.commit()
    session.expunge_all()  # quên hết object đã nạp, như một request mới

    customer = await session.scalar(select(Customer))
    assert customer is not None
    with pytest.raises(InvalidRequestError, match="lazy='raise'"):
        _ = customer.documents


async def test_phone_must_be_unique(session: AsyncSession) -> None:
    session.add_all([Customer(full_name="A", phone="0909"), Customer(full_name="B", phone="0909")])
    with pytest.raises(IntegrityError, match="uq_customers_phone"):
        await session.flush()


async def test_null_phone_is_allowed_many_times(session: AsyncSession) -> None:
    # UNIQUE trong PostgreSQL bỏ qua NULL: nhiều khách chưa có số điện thoại vẫn được.
    session.add_all([Customer(full_name="A"), Customer(full_name="B")])
    await session.flush()


@pytest.mark.parametrize("price", [0, -1])
async def test_price_must_be_positive(session: AsyncSession, price: int) -> None:
    session.add(make_car(price_vnd=price))
    with pytest.raises(IntegrityError, match="ck_cars_price_positive"):
        await session.flush()


async def test_delete_customer_with_documents_is_restricted(session: AsyncSession) -> None:
    customer = Customer(full_name="An")
    session.add(Document(kind=DocumentKind.EMAIL, raw_text="...", customer=customer))
    await session.flush()
    with pytest.raises(IntegrityError, match="fk_documents_customer_id_customers"):
        await session.execute(text("DELETE FROM customers WHERE id = :id"), {"id": customer.id})


async def test_enum_is_stored_as_value(session: AsyncSession) -> None:
    session.add(Document(kind=DocumentKind.CONTRACT, raw_text="Hợp đồng..."))
    await session.flush()
    assert await session.scalar(text("SELECT kind::text FROM documents")) == "contract"


async def test_jsonb_roundtrip_and_query_inside(session: AsyncSession) -> None:
    extracted = {"customer": "Trần Bình", "model": "VF8", "price_vnd": 1_150_000_000}
    session.add(Document(kind=DocumentKind.QUOTE, raw_text="...", extracted=extracted))
    session.add(Document(kind=DocumentKind.QUOTE, raw_text="...", extracted={"model": "VF9"}))
    await session.flush()

    found = await session.scalars(
        select(Document).where(Document.extracted["model"].astext == "VF8")
    )
    docs = list(found)
    assert len(docs) == 1
    assert docs[0].extracted == extracted


def test_models_and_migrations_are_in_sync(migrated_db: str) -> None:
    # Sửa model mà quên tạo migration thì test này đỏ.
    command.check(alembic_config())


def test_downgrade_then_upgrade_again(migrated_db: str) -> None:
    cfg = alembic_config()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
