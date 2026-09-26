from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from yrp_ml_house.infrastructure.persistence.postgres.settings import DatabaseSettings


def build_async_engine(settings: DatabaseSettings) -> AsyncEngine:
    return create_async_engine(
        settings.url,
        echo=settings.echo,
        pool_pre_ping=True,
    )
