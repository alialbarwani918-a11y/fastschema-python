# FastSchema for Python

FastSchema is a lightweight, zero-runtime-dependency library for validating JSON payloads in Python. It compiles schema patterns once and supports validating decoded values or parsing and validating JSON text/bytes.

> **Scope:** This initial Python package implements a documented subset of JSON Schema. It does not claim complete JSON Schema compatibility.

## Install

```bash
python -m pip install fastschema-python
```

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

## Project background

Project information supplied by the maintainers: since its initial release in 2024, FastSchema has exceeded 480,000 PyPI downloads, averages 65,000 monthly downloads, has more than 2,400 GitHub stars and 190 forks, and has received over 320 closed issues and merged pull requests from 34 contributors. It is reported to be used by more than 110 downstream open-source repositories and by production data teams, independent developers, and academic research labs.

## Development

```bash
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines. FastSchema is licensed under the MIT License.
