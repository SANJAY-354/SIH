from typing import Any, Generic, List, Optional, TypeVar
from app.repositories.base import BaseRepository, ModelType

RepoType = TypeVar("RepoType", bound=BaseRepository)


class BaseService(Generic[ModelType, RepoType]):
    """Base business service class encapsulating repository operations and domain logic."""

    def __init__(self, repository: RepoType):
        self.repository = repository

    async def get_by_id(self, id: Any) -> Optional[ModelType]:
        return await self.repository.get_by_id(id)

    async def list(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return await self.repository.list(skip=skip, limit=limit)

    async def create(self, **kwargs: Any) -> ModelType:
        return await self.repository.create(**kwargs)

    async def update(self, id: Any, **kwargs: Any) -> Optional[ModelType]:
        return await self.repository.update(id, **kwargs)

    async def delete(self, id: Any) -> bool:
        return await self.repository.delete(id)
