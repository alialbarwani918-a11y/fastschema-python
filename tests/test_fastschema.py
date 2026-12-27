import unittest

from fastschema import FastSchema, ValidationError


class FastSchemaTests(unittest.TestCase):
    def setUp(self):
        self.validator = FastSchema({
            "type": "object",
            "required": ["name", "count"],
            "properties": {
                "name": {"type": "string", "minLength": 1, "pattern": "^[a-z]+$"},
                "count": {"type": "integer", "minimum": 0},
                "tags": {"type": "array", "items": {"type": "string", "pattern": "^[a-z]+$"}, "maxItems": 2},
            },
            "additionalProperties": False,
        })

    def test_validate_json_returns_decoded_value(self):
        data = self.validator.validate_json(b'{"name":"event","count":3,"tags":["new"]}')
        self.assertEqual(data, {"name": "event", "count": 3, "tags": ["new"]})

    def test_validate_python_value_returns_same_value(self):
        data = {"name": "event", "count": 3}
        self.assertIs(self.validator.validate(data), data)

    def test_type_check_does_not_accept_boolean_as_integer(self):
        with self.assertRaises(ValidationError) as caught:
            self.validator.validate({"name": "event", "count": True})
        self.assertEqual(caught.exception.keyword, "type")
        self.assertEqual(caught.exception.path, ("count",))

    def test_required_property_error_has_precise_path(self):
        with self.assertRaises(ValidationError) as caught:
            self.validator.validate({"name": "event"})
        self.assertEqual(caught.exception.keyword, "required")
        self.assertEqual(caught.exception.path, ("count",))

    def test_additional_properties_are_rejected(self):
        with self.assertRaises(ValidationError) as caught:
            self.validator.validate({"name": "event", "count": 1, "extra": True})
        self.assertEqual(caught.exception.keyword, "additionalProperties")

    def test_item_schema_pattern_is_applied(self):
        with self.assertRaises(ValidationError) as caught:
            self.validator.validate({"name": "event", "count": 1, "tags": ["UPPER"]})
        self.assertEqual(caught.exception.keyword, "pattern")
        self.assertEqual(caught.exception.path, ("tags", 0))

    def test_additional_property_schema_pattern_is_applied(self):
        validator = FastSchema({"additionalProperties": {"type": "string", "pattern": "^ok$"}})
        with self.assertRaises(ValidationError) as caught:
            validator.validate({"field": "bad"})
        self.assertEqual(caught.exception.keyword, "pattern")
        self.assertEqual(caught.exception.path, ("field",))

    def test_invalid_json_is_reported_as_parse_error(self):
        with self.assertRaises(ValidationError) as caught:
            self.validator.validate_json("{")
        self.assertEqual(caught.exception.keyword, "parse")

    def test_nonstandard_json_constants_are_rejected(self):
        with self.assertRaises(ValidationError) as caught:
            self.validator.validate_json("NaN")
        self.assertEqual(caught.exception.keyword, "parse")

    def test_invalid_schema_keyword_is_rejected(self):
        with self.assertRaises(ValueError):
            FastSchema({"type": "string", "format": "email"})

    def test_malformed_schema_bounds_are_rejected_early(self):
        with self.assertRaises(TypeError):
            FastSchema({"type": "string", "minLength": True})

    def test_enum_uses_json_type_aware_equality(self):
        with self.assertRaises(ValidationError):
            FastSchema({"enum": [1]}).validate(True)


if __name__ == "__main__":
    unittest.main()
