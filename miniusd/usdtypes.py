"""Value type table for miniUSD attributes.

check_value(type_name, value) returns a converted copy of `value` or raises
CompileError. Conversion keeps `raw` so the writer prints the source text
(e.g. an int 0 promoted to float still prints as "0").
"""
from .ast import Value
from .errors import CompileError

# Scalar types: which Value.kind they accept.
SCALAR_KIND = {
    'bool': 'boolean',
    'int': 'number',
    'float': 'number',
    'double': 'number',
    'string': 'string',
    'token': 'string',
}

# Vector types: number of components (each component is a float).
VECTOR_SIZE = {
    'float2': 2,
    'float3': 3,
    'double3': 3,
    'color3f': 3,
    'point3f': 3,
}

FLOATING = {'float', 'double'}
INT_MIN, INT_MAX = -2**31, 2**31 - 1  # USD int is 32-bit


def fail(code, value, message):
    loc = value.location
    raise CompileError(code, loc.file, loc.line, loc.col, message)


def check_value(type_name, value):
    """Check one authored value against its declared type and convert it."""
    if type_name.endswith('[]'):
        return check_array(type_name[:-2], value)
    if type_name in VECTOR_SIZE:
        return check_vector(type_name, value)
    return check_scalar(type_name, value)


def check_scalar(type_name, value):
    expected = SCALAR_KIND[type_name]
    if value.kind != expected:
        fail('SEM001', value, f'expected {type_name}, got {value.kind}')
    if type_name == 'int' and not isinstance(value.data, int):
        fail('SEM001', value, f'expected int, got {value.raw}')
    if type_name == 'int' and not INT_MIN <= value.data <= INT_MAX:
        fail('SEM001', value, f'{value.raw} is outside the 32-bit int range')
    if type_name in FLOATING:
        # int -> float promotion; raw text stays as written
        try:
            return Value('number', float(value.data), value.raw, value.location)
        except OverflowError:
            fail('SEM001', value, f'{value.raw} is too large for {type_name}')
    return value


def check_vector(type_name, value):
    size = VECTOR_SIZE[type_name]
    if value.kind != 'tuple':
        fail('SEM001', value, f'expected {type_name} tuple, got {value.kind}')
    if len(value.data) != size:
        fail('SEM002', value, f'{type_name} expects {size} components, got {len(value.data)}')
    parts = [check_scalar('float', part) for part in value.data]
    return Value('tuple', parts, value.raw, value.location)


def check_array(element_type, value):
    if value.kind != 'array':
        fail('SEM001', value, f'expected {element_type}[] array, got {value.kind}')
    items = [check_value(element_type, item) for item in value.data]
    return Value('array', items, value.raw, value.location)
