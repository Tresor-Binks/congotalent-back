from sqlalchemy import BigInteger, Enum, ForeignKey
from sqlalchemy.orm import mapped_column

from app.database.base import Base

__all__ = ["Base", "pk", "fk", "enum_type"]


def pk():
    return mapped_column(BigInteger, primary_key=True, autoincrement=True)


def fk(target: str, ondelete: str = "CASCADE", **kwargs):
    return mapped_column(BigInteger, ForeignKey(target, ondelete=ondelete), **kwargs)


def enum_type(cls):
    """ENUM MySQL natif contenant les valeurs de l'énumération."""
    return Enum(cls, values_callable=lambda c: [m.value for m in c], name=cls.__name__.lower())
