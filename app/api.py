"""
api.py — все маршруты API в одном месте (максимально просто).

Эндпоинты:
- GET  /health                     — проверка, что сервис жив.
- CRUD /products                   — список, создание, чтение, редактирование, удаление.
- POST /orders                     — создание заказа с позициями (списывает stock, если хватает).
- GET  /orders                     — список заказов с пересчитанной суммой.
- GET  /orders/{order_id}          — детали заказа.
- PATCH /orders/{order_id}/status  — смена статуса (new -> paid -> shipped, отмена cancelled).

Особенности:
- НЕТ авторизации, чтобы проще тестировать Postman/pytest.
- Проверка остатков на складе при создании заказа.
- Цена копируется в позицию (snapshot), итого не меняется, если цену товара позже изменят.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from typing import List

from app.db import get_db
from app import models, schemas

router = APIRouter()

# ---------- Health ----------
@router.get("/health")
def health():
    return {"status": "ok"}

# ---------- Products ----------
@router.get("/products", response_model=List[schemas.ProductOut])
def list_products(db: Session = Depends(get_db)):
    rows = db.execute(select(models.Product).order_by(models.Product.id.desc())).scalars().all()
    return rows

@router.post("/products", response_model=schemas.ProductOut, status_code=201)
def create_product(payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    p = models.Product(name=payload.name, price_cents=payload.price_cents, stock=payload.stock)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p

@router.get("/products/{product_id}", response_model=schemas.ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.get(models.Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return p

@router.patch("/products/{product_id}", response_model=schemas.ProductOut)
def update_product(product_id: int, payload: schemas.ProductUpdate, db: Session = Depends(get_db)):
    p = db.get(models.Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    if payload.name is not None:
        p.name = payload.name
    if payload.price_cents is not None:
        p.price_cents = payload.price_cents
    if payload.stock is not None:
        p.stock = payload.stock
    db.add(p)
    db.commit()
    db.refresh(p)
    return p

@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    p = db.get(models.Product, product_id)
    if not p:
        return
    db.delete(p)
    db.commit()
    return

# ---------- Orders ----------
def _serialize_order(db: Session, order: models.Order) -> schemas.OrderOut:
    """
    Сборка ответа заказа в удобный словарь:
    - берём все позиции,
    - считаем line_total и total_cents,
    - возвращаем структуру под OrderOut.
    """
    items: List[schemas.OrderItemOut] = []
    total = 0

    rows = db.execute(
        select(models.OrderItem).where(models.OrderItem.order_id == order.id).order_by(models.OrderItem.id)
    ).scalars().all()

    for it in rows:
        line_total = it.quantity * it.price_cents_snapshot
        total += line_total
        items.append(
            schemas.OrderItemOut(
                product_id=it.product_id,
                quantity=it.quantity,
                price_cents_snapshot=it.price_cents_snapshot,
                line_total_cents=line_total,
            )
        )

    return schemas.OrderOut(
        id=order.id,
        customer_name=order.customer_name,
        status=order.status,  # type: ignore
        items=items,
        total_cents=total,
    )

@router.post("/orders", response_model=schemas.OrderOut, status_code=201)
def create_order(payload: schemas.OrderCreate, db: Session = Depends(get_db)):
    # 1) Собираем продукты и проверяем наличие
    product_map = {}
    for item in payload.items:
        prod = db.get(models.Product, item.product_id)
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
        if prod.stock < item.quantity:
            raise HTTPException(status_code=400, detail=f"Not enough stock for product {prod.id}")
        product_map[item.product_id] = prod

    # 2) Создаём заказ
    order = models.Order(customer_name=payload.customer_name, status="new")
    db.add(order)
    db.flush()  # получим order.id, не коммитя транзакцию

    # 3) Создаём позиции + списываем остатки
    for item in payload.items:
        prod = product_map[item.product_id]
        prod.stock -= item.quantity  # списываем
        db.add(prod)
        db.add(models.OrderItem(
            order_id=order.id,
            product_id=prod.id,
            quantity=item.quantity,
            price_cents_snapshot=prod.price_cents,  # фиксируем цену на момент покупки
        ))

    db.commit()
    db.refresh(order)
    return _serialize_order(db, order)

@router.get("/orders", response_model=List[schemas.OrderOut])
def list_orders(db: Session = Depends(get_db)):
    orders = db.execute(select(models.Order).order_by(models.Order.id.desc())).scalars().all()
    return [_serialize_order(db, o) for o in orders]

@router.get("/orders/{order_id}", response_model=schemas.OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    o = db.get(models.Order, order_id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    return _serialize_order(db, o)

@router.patch("/orders/{order_id}/status", response_model=schemas.OrderOut)
def set_status(order_id: int, status_change: dict, db: Session = Depends(get_db)):
    """
    Простой переход статусов — без сложной логики:
    допускаем только значения: new|paid|shipped|cancelled.
    """
    allowed = {"new", "paid", "shipped", "cancelled"}
    new_status = status_change.get("status")
    if new_status not in allowed:
        raise HTTPException(status_code=422, detail="Invalid status")

    o = db.get(models.Order, order_id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")

    o.status = new_status
    db.add(o)
    db.commit()
    db.refresh(o)
    return _serialize_order(db, o)
