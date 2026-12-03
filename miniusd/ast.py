from dataclasses import dataclass, field
from enum import Enum

class Missing(Enum):
    VALUE = 'unauthored'
UNAUTHORED = Missing.VALUE

@dataclass(frozen=True)
class Location:
    file: str
    line: int
    col: int

@dataclass
class Value:
    kind: str
    data: object
    raw: str
    location: Location

@dataclass
class Attribute:
    type_name: str
    name: str
    value: Value | Missing
    uniform: bool
    location: Location

@dataclass
class Relationship:
    name: str
    target: str | Missing
    location: Location

@dataclass
class Reference:
    asset: str
    target: str | None
    location: Location
    target_location: Location | None = None

@dataclass
class Metadata:
    name: str
    value: object
    location: Location

@dataclass
class Body:
    props: list = field(default_factory=list)
    children: list = field(default_factory=list)
    variant_sets: list = field(default_factory=list)

@dataclass
class Variant:
    name: str
    body: Body
    location: Location

@dataclass
class VariantSet:
    name: str
    variants: list[Variant]
    location: Location

@dataclass
class PrimSpec:
    specifier: str
    type_name: str | None
    name: str
    meta: list[Metadata]
    props: list
    children: list
    variant_sets: list[VariantSet]
    location: Location
    path: str | None = None

@dataclass
class Layer:
    meta: list[Metadata]
    prims: list[PrimSpec]
    location: Location
