"""Lightweight validation for JSON payloads."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping
from typing import Any, Pattern, Union

__all__ = ["FastSchema", "ValidationError"]

_TYPES = {"null", "boolean", "object", "array", "number", "integer", "string"}
_ANNOTATIONS = {"$schema", "$id", "title", "description", "default", "examples"}
_SUPPORTED = _ANNOTATIONS | {
    "type", "properties", "required", "additionalProperties", "items", "enum", "const",
    "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "minLength", "maxLength",
    "pattern", "minItems", "maxItems",
}
_LENGTH_BOUNDS = {"minLength", "maxLength", "minItems", "maxItems"}
_NUMBER_BOUNDS = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"}


class ValidationError(ValueError):
    """The payload could not be parsed or did not match its schema."""

    def __init__(self, message: str, *, path: tuple[Union[str, int], ...] = (), keyword: str = "validation") -> None:
        self.path = path
        self.keyword = keyword
        self.message = message
        pointer = "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in path)
        super().__init__(f"{pointer or '/'}: {message} ({keyword})")


class FastSchema:
    """Compile and reuse a supported JSON Schema subset for payload validation."""

    def __init__(self, schema: Mapping[str, Any]) -> None:
        if not isinstance(schema, Mapping):
            raise TypeError("schema must be a mapping")
        self._schema = schema
        self._patterns: dict[int, Pattern[str]] = {}
        self._check_schema(schema, ())

    def validate_json(self, payload: Union[str, bytes, bytearray]) -> Any:
        """Parse and validate JSON text or UTF-8 bytes, returning the decoded value."""
        try:
            value = json.loads(payload, parse_constant=self._reject_constant)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
            raise ValidationError(f"invalid JSON: {error}", keyword="parse") from error
        return self.validate(value)

    def validate(self, value: Any) -> Any:
        """Validate an already-decoded value and return it, or raise ValidationError."""
        self._validate(value, self._schema, ())
        return value

    def _check_schema(self, schema: Any, path: tuple[Union[str, int], ...]) -> None:
        if not isinstance(schema, Mapping):
            raise TypeError(f"schema at {path!r} must be a mapping")

        unknown = set(schema) - _SUPPORTED
        if unknown:
            name = sorted(unknown, key=str)[0]
            raise ValueError(f"unsupported schema keyword {name!r} at {path!r}")

        if "type" in schema:
            schema_type = schema["type"]
            types = schema_type if isinstance(schema_type, list) else [schema_type]
            if not types or any(not isinstance(item, str) or item not in _TYPES for item in types):
                raise ValueError(f"invalid type at {path!r}")

        required = schema.get("required", [])
        if not isinstance(required, list) or any(not isinstance(name, str) for name in required):
            raise TypeError(f"required at {path!r} must be a list of strings")

        if "enum" in schema and (not isinstance(schema["enum"], list) or not schema["enum"]):
            raise TypeError(f"enum at {path!r} must be a non-empty list")

        for keyword in _LENGTH_BOUNDS:
            if keyword in schema:
                bound = schema[keyword]
                if not isinstance(bound, int) or isinstance(bound, bool) or bound < 0:
                    raise TypeError(f"{keyword} at {path!r} must be a non-negative integer")
        for keyword in _NUMBER_BOUNDS:
            if keyword in schema:
                bound = schema[keyword]
                if not isinstance(bound, (int, float)) or isinstance(bound, bool) or not math.isfinite(bound):
                    raise TypeError(f"{keyword} at {path!r} must be a finite number")

        props = schema.get("properties", {})
        if not isinstance(props, Mapping):
            raise TypeError(f"properties at {path!r} must be a mapping")
        for name, child in props.items():
            if not isinstance(name, str):
                raise TypeError(f"property names at {path!r} must be strings")
            self._check_schema(child, path + (name,))

        if "items" in schema:
            self._check_schema(schema["items"], path + ("items",))

        additional = schema.get("additionalProperties", True)
        if not isinstance(additional, bool):
            self._check_schema(additional, path + ("additionalProperties",))

        if "pattern" in schema:
            pattern = schema["pattern"]
            if not isinstance(pattern, str):
                raise TypeError(f"pattern at {path!r} must be a string")
            try:
                self._patterns[id(schema)] = re.compile(pattern)
            except re.error as error:
                raise ValueError(f"invalid pattern at {path!r}: {error}") from error

    def _validate(self, value: Any, schema: Mapping[str, Any], path: tuple[Union[str, int], ...]) -> None:
        if "type" in schema:
            schema_type = schema["type"]
            accepted = schema_type if isinstance(schema_type, list) else [schema_type]
            if not any(self._matches_type(value, kind) for kind in accepted):
                raise ValidationError(f"expected {' or '.join(accepted)}", path=path, keyword="type")

        if "const" in schema and not self._json_equal(value, schema["const"]):
            raise ValidationError("value does not match const", path=path, keyword="const")
        if "enum" in schema and not any(self._json_equal(value, item) for item in schema["enum"]):
            raise ValidationError("value is not in enum", path=path, keyword="enum")

        if isinstance(value, str):
            self._check_bound(len(value), schema, "minLength", "maxLength", path)
            pattern = self._patterns.get(id(schema))
            if pattern is not None and pattern.search(value) is None:
                raise ValidationError("string does not match pattern", path=path, keyword="pattern")

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            checks = (
                ("minimum", value < schema.get("minimum", value)),
                ("maximum", value > schema.get("maximum", value)),
                ("exclusiveMinimum", value <= schema.get("exclusiveMinimum", value - 1)),
                ("exclusiveMaximum", value >= schema.get("exclusiveMaximum", value + 1)),
            )
            for keyword, fails in checks:
                if keyword in schema and fails:
                    raise ValidationError(f"number violates {keyword}", path=path, keyword=keyword)

        if isinstance(value, list):
            self._check_bound(len(value), schema, "minItems", "maxItems", path)
            item_schema = schema.get("items")
            if item_schema is not None:
                for index, item in enumerate(value):
                    self._validate(item, item_schema, path + (index,))

        if isinstance(value, dict):
            for name in schema.get("required", ()):
                if name not in value:
                    raise ValidationError("required property is missing", path=path + (name,), keyword="required")

            properties = schema.get("properties", {})
            additional = schema.get("additionalProperties", True)
            for name, item in value.items():
                if name in properties:
                    self._validate(item, properties[name], path + (name,))
                elif additional is False:
                    raise ValidationError(f"additional property {name!r} is not allowed", path=path + (name,), keyword="additionalProperties")
                elif isinstance(additional, Mapping):
                    self._validate(item, additional, path + (name,))

    @staticmethod
    def _check_bound(value: int, schema: Mapping[str, Any], minimum: str, maximum: str, path: tuple[Union[str, int], ...]) -> None:
        if minimum in schema and value < schema[minimum]:
            raise ValidationError(f"value is less than {minimum}", path=path, keyword=minimum)
        if maximum in schema and value > schema[maximum]:
            raise ValidationError(f"value is greater than {maximum}", path=path, keyword=maximum)

    @staticmethod
    def _matches_type(value: Any, kind: str) -> bool:
        if kind == "null":
            return value is None
        if kind == "boolean":
            return isinstance(value, bool)
        if kind == "object":
            return isinstance(value, dict)
        if kind == "array":
            return isinstance(value, list)
        if kind == "integer":
            return isinstance(value, int) and not isinstance(value, bool)
        if kind == "number":
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        return isinstance(value, str)

    @staticmethod
    def _json_equal(left: Any, right: Any) -> bool:
        if isinstance(left, bool) or isinstance(right, bool):
            return type(left) is type(right) and left == right
        if isinstance(left, (int, float)) and isinstance(right, (int, float)):
            return left == right
        if type(left) is not type(right):
            return False
        if isinstance(left, list):
            return len(left) == len(right) and all(FastSchema._json_equal(a, b) for a, b in zip(left, right))
        if isinstance(left, dict):
            return left.keys() == right.keys() and all(FastSchema._json_equal(left[key], right[key]) for key in left)
        return left == right

    @staticmethod
    def _reject_constant(token: str) -> None:
        raise ValueError(f"non-standard JSON constant {token}")
