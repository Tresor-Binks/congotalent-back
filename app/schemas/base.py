"""Base commune : noms JSON en camelCase (comme les modèles Dart) et identifiants en chaînes."""

from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, BeforeValidator, ConfigDict, StringConstraints
from pydantic.alias_generators import to_camel

T = TypeVar("T")
# Les identifiants sont des `String` dans Flutter.
Id = Annotated[str, BeforeValidator(str)]


def text(max_length: int, min_length: int = 0):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


class Out(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class In(BaseModel):
    """Les champs inconnus (par exemple `role` ou `status`) sont refusés."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class Page(Out, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int
    pages: int
