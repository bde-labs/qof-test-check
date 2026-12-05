import json
import re
from datetime import date
from decimal import Decimal


class InputError(ValueError):
    pass


def parse_bytes(data: bytes) -> object:
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise InputError('repeated key')
            result[key] = value
        return result

    def constant(value):
        raise InputError('invalid constant')
    try:
        return json.loads(data.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant)
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise InputError(str(exc)) from exc


def obj(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise InputError('object keys')
    return value


def array(value):
    if not isinstance(value, list):
        raise InputError('expected list')
    return value


def number(value, pattern):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise InputError('invalid number')
    return Decimal(value)


def amount(value):
    return number(value, r'[0-9]{1,15}(\.[0-9]{1,2})?')


def rate(value):
    return number(value, r'0(\.[0-9]{1,4})?')


def line(value):
    return number(value, r'[0-9]{1,3}(\.[0-9]{1,3})?')


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        raise InputError('invalid date')
    try:
        result = date.fromisoformat(value)
    except ValueError as exc:
        raise InputError('invalid date') from exc
    if not 1900 <= result.year <= 2199:
        raise InputError('date year')
    return result


def month(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', value):
        raise InputError('invalid month')
    return day(value + '-01')


def boolean(value):
    if type(value) is not bool:
        raise InputError('invalid boolean')
    return value
