from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Path

from api.deps import ProductRepositoryDep
from api.schemas import ProductResponse

router = APIRouter(tags=["products"])


@router.get("/product/{product_id}")
async def get_product(
    product_id: Annotated[UUID, Path(description="Product UUID primary key")],
    product_repo: ProductRepositoryDep,
) -> ProductResponse:
    row = await product_repo.get_by_id(product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return ProductResponse.from_db_row(row)