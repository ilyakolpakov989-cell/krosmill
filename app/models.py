"""
models.py — единственный набор ORM-моделей для мини-магазина:
- Product: товар
- Order: заказ
- OrderItem: позиция заказа (с snapshot цены)
- UserEntry: заявки из формы обратной связи
"""
from datetime import datetime
from sqlalchemy import Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import mapped_column
from app.db import Base


class Product(Base):
    __tablename__ = "products"

    id = mapped_column(Integer, primary_key=True, index=True)
    name = mapped_column(String(200), nullable=False, index=True)
    price_cents = mapped_column(Integer, nullable=False, default=0)  # цена в центах
    stock = mapped_column(Integer, nullable=False, default=0)        # остаток
    created_at = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class Order(Base):
    __tablename__ = "orders"

    id = mapped_column(Integer, primary_key=True, index=True)
    customer_name = mapped_column(String(200), nullable=False)
    status = mapped_column(String(20), nullable=False, default="new")  # new|paid|shipped|cancelled
    created_at = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class OrderItem(Base):
    __tablename__ = "order_items"

    id = mapped_column(Integer, primary_key=True, index=True)
    order_id = mapped_column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = mapped_column(Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity = mapped_column(Integer, nullable=False, default=1)
    price_cents_snapshot = mapped_column(Integer, nullable=False, default=0)  # цена товара на момент покупки


class UserEntry(Base):
    """
    Запись из формы обратной связи (/contact).
    Показываем на странице /users.
    """
    __tablename__ = "user_entries"

    id = mapped_column(Integer, primary_key=True, index=True)
    name = mapped_column(String(200), nullable=False)
    email = mapped_column(String(200), nullable=False)
    message = mapped_column(String(2000), nullable=False)
    created_at = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
