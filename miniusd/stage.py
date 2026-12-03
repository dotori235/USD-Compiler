from dataclasses import dataclass
from .ast import Location, Value, Missing

@dataclass
class ComposedProperty:
    name: str
    kind: str  # attribute or relationship
    type_name: str | None
    value: Value | str | Missing
    uniform: bool
    origin_file: str
    origin_kind: str
    location: Location

@dataclass
class ComposedPrim:
    path: str
    specifier: str
    type_name: str | None
    props: dict[str, ComposedProperty]
    children: list['ComposedPrim']

@dataclass
class Stage:
    default_prim: str | None
    root_prims: list[ComposedPrim]
