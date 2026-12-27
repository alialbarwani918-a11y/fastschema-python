# FastSchema for Python

FastSchema for Python is an early-stage, lightweight implementation for validating JSON payloads. Its runtime has no third-party dependencies. A validator compiles regular-expression patterns once and can be reused to validate decoded values or parse and validate JSON text/bytes.

This repository is a new Python implementation; it is not a claim of affiliation with other projects named FastSchema. It implements the documented subset below, not the full JSON Schema specification. It has not yet been published to PyPI.

## Quick start

```python
from fastschema import FastSchema, ValidationError

validator = FastSchema({
    "type": "object",
    "required": ["event", "count"],
    "properties": {
        "event": {"type": "string", "minLength": 1},
        "count": {"type": "integer", "minimum": 0},
    },
    "additionalProperties": False,
})

try:
    event = validator.validate_json(b'{"event":"click","count":3}')
except ValidationError as error:
    print(error)
else:
    print(event)
```

Create a `FastSchema` once and reuse it for multiple messages. `validate_json` returns the decoded value when valid; `validate` checks an already-decoded Python value and returns it. Both raise `ValidationError` on the first failure. The exception exposes `path` (a tuple), `keyword`, and `message`.

## Supported keywords

`type` (`null`, `boolean`, `object`, `array`, `number`, `integer`, `string`), `properties`, `required`, `additionalProperties` (boolean or schema), `items`, `enum`, `const`, `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `minLength`, `maxLength`, `pattern`, `minItems`, and `maxItems`. Unknown schema keywords are rejected rather than silently ignored. `$schema`, `$id`, `title`, `description`, `default`, and `examples` are accepted as annotations.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install .
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines. FastSchema is licensed under the MIT License.
