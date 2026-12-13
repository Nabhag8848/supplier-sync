from __future__ import annotations

from typing import Annotated

from db.repositories import ProductRepository
from fastapi import Depends, Request

from supabase import AsyncClient


async def get_supabase(request: Request) -> AsyncClient:
    return request.app.state.supabase


SupabaseDep = Annotated[AsyncClient, Depends(get_supabase)]


def get_product_repository(client: SupabaseDep) -> ProductRepository:
    return ProductRepository(client)


ProductRepositoryDep = Annotated[ProductRepository, Depends(get_product_repository)]

__all__ = [
    "ProductRepositoryDep",
    "SupabaseDep",
    "get_product_repository",
    "get_supabase",
]