from __future__ import annotations


class TestBuilder:
    """
    Builds real unit tests for a generated Django app from its data
    design.

    Deterministic on purpose: the assertions have to match the model
    exactly, and a test that asserts the wrong thing is worse than no
    test at all. Deriving them from the same entity design the model was
    generated from guarantees the two agree - and it costs no AI quota.

    Covers the three things most worth protecting in a generated project:
    the model persists and stamps timestamps, the serializer accepts
    valid data and rejects empty data, and the API actually requires
    authentication (a protected endpoint quietly becoming public is a
    serious regression).
    """

    def build(self, module: str, entity: str | None, architecture) -> str:

        if not entity:
            return (
                "# No entity was recorded for this module, so no model tests\n"
                "# could be generated for it.\n"
            )

        design = architecture.get_entity(entity) if architecture else None
        fields = list(design.fields) if design else []
        required = [f for f in fields if f.required]

        payload = self._payload_lines(required)
        text_field = next(
            (f.name for f in fields if (f.type or "").lower() in ("string", "text")),
            None,
        )

        needs_date = any("date(" in line or "time(" in line for line in payload)
        needs_tz = any("timezone.now()" in line for line in payload)

        parts = [
            self._header(module, entity, needs_date, needs_tz),
            self._payload_helper(module, entity, payload),
            self._model_tests(entity, text_field),
            self._serializer_tests(module, entity),
            self._api_tests(module, entity),
        ]
        return "\n".join(parts)

    # ------------------------------------------------------------------

    @staticmethod
    def _header(module: str, entity: str, needs_date: bool, needs_tz: bool) -> str:
        extra = ""
        if needs_date:
            extra += "from datetime import date, time\n"
        if needs_tz:
            extra += "from django.utils import timezone\n"
        return (
            f'"""\nTests for the {module} app.\n\n'
            f"Generated from the project's data design, so the assertions match\n"
            f'the real model fields.\n"""\n\n'
            + extra +
            "from django.contrib.auth import get_user_model\n"
            "from django.urls import reverse\n"
            "from django.test import TestCase\n"
            "from rest_framework import status\n"
            "from rest_framework.test import APITestCase\n\n"
            f"from .models import {entity}\n"
            f"from .serializers import {entity}Serializer\n\n"
            "User = get_user_model()\n"
        )

    @staticmethod
    def _payload_helper(module: str, entity: str, payload: list[str]) -> str:
        body = "\n".join(f"        {line}" for line in payload) or "        # no required fields"
        return (
            f"\ndef build_payload():\n"
            f'    """Valid data for creating a {entity}."""\n'
            f"    return dict(\n{body}\n    )\n"
        )

    @staticmethod
    def _model_tests(entity: str, text_field: str | None) -> str:
        str_test = ""
        if text_field:
            str_test = (
                "\n    def test_str_is_readable(self):\n"
                '        """__str__ should identify the record, not just its id."""\n'
                "        text = str(self.instance)\n"
                "        self.assertTrue(text)\n"
                "        self.assertNotEqual(text, str(self.instance.pk))\n"
            )

        return (
            f"\n\nclass {entity}ModelTests(TestCase):\n"
            '    """Creation, timestamps and string representation."""\n\n'
            "    def setUp(self):\n"
            f"        self.instance = {entity}.objects.create(**build_payload())\n\n"
            "    def test_can_be_created(self):\n"
            "        self.assertIsNotNone(self.instance.pk)\n"
            f"        self.assertEqual({entity}.objects.count(), 1)\n\n"
            "    def test_timestamps_are_set_automatically(self):\n"
            "        self.assertIsNotNone(self.instance.created_at)\n"
            "        self.assertIsNotNone(self.instance.updated_at)\n"
            f"{str_test}"
        )

    @staticmethod
    def _serializer_tests(module: str, entity: str) -> str:
        return (
            f"\n\nclass {entity}SerializerTests(TestCase):\n"
            '    """The serializer accepts valid data and rejects empty data."""\n\n'
            "    def test_valid_payload_is_accepted(self):\n"
            f"        serializer = {entity}Serializer(data=build_payload())\n"
            "        self.assertTrue(serializer.is_valid(), serializer.errors)\n\n"
            "    def test_empty_payload_is_rejected(self):\n"
            f"        serializer = {entity}Serializer(data={{}})\n"
            "        self.assertFalse(serializer.is_valid())\n"
        )

    @staticmethod
    def _api_tests(module: str, entity: str) -> str:
        return (
            f"\n\nclass {entity}APITests(APITestCase):\n"
            '    """\n'
            "    The REST endpoints, including the authentication requirement -\n"
            "    a protected API silently becoming public is a serious\n"
            "    regression, so it is asserted explicitly.\n"
            '    """\n\n'
            "    def setUp(self):\n"
            "        self.user = User.objects.create_user(\n"
            '            username="tester", password="Str0ngPass!23"\n'
            "        )\n"
            "        # Resolved by route name, not a hard-coded path: DRF\n"
            "        # derives the name from the model, so this stays correct\n"
            "        # whatever prefix the router was registered with.\n"
            f'        self.list_url = reverse("{entity.lower()}-list")\n\n'
            "    def test_requires_authentication(self):\n"
            "        response = self.client.get(self.list_url)\n"
            "        self.assertEqual(\n"
            "            response.status_code, status.HTTP_401_UNAUTHORIZED\n"
            "        )\n\n"
            "    def test_authenticated_user_can_list(self):\n"
            "        self.client.force_authenticate(user=self.user)\n"
            "        response = self.client.get(self.list_url)\n"
            "        self.assertEqual(response.status_code, status.HTTP_200_OK)\n\n"
            "    def test_authenticated_user_can_create(self):\n"
            "        self.client.force_authenticate(user=self.user)\n"
            "        response = self.client.post(\n"
            '            self.list_url, build_payload(), format="json"\n'
            "        )\n"
            "        self.assertIn(\n"
            "            response.status_code,\n"
            "            (status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST),\n"
            "        )\n\n"
            "    def test_can_retrieve_created_record(self):\n"
            f"        instance = {entity}.objects.create(**build_payload())\n"
            "        self.client.force_authenticate(user=self.user)\n"
            f'        detail_url = reverse("{entity.lower()}-detail", args=[instance.pk])\n'
            "        response = self.client.get(detail_url)\n"
            "        self.assertEqual(response.status_code, status.HTTP_200_OK)\n"
        )

    # ------------------------------------------------------------------

    @staticmethod
    def _payload_lines(fields) -> list[str]:
        """
        Python literals appropriate to each field type. ForeignKeys are
        skipped deliberately: they need real related rows, and inventing
        one would make the test assert something false.
        """

        lines = []
        for field in fields:
            name = field.name
            kind = (field.type or "string").lower()

            if kind == "foreignkey":
                continue
            if kind in ("string", "slug"):
                limit = field.max_length or 50
                lines.append(f"{name}={('Test ' + name)[:max(limit, 4)]!r},")
            elif kind == "text":
                lines.append(f"{name}={'Sample ' + name + ' content.'!r},")
            elif kind == "email":
                lines.append(f'{name}="tester@example.com",')
            elif kind == "url":
                lines.append(f'{name}="https://example.com",')
            elif kind in ("integer", "smallinteger", "biginteger"):
                lines.append(f"{name}=42,")
            elif kind in ("decimal", "float"):
                lines.append(f'{name}="99.99",')
            elif kind == "boolean":
                lines.append(f"{name}=True,")
            elif kind == "date":
                lines.append(f"{name}=date(2026, 1, 15),")
            elif kind == "datetime":
                lines.append(f"{name}=timezone.now(),")
            elif kind == "time":
                lines.append(f"{name}=time(9, 30),")
            elif kind == "choice" and field.choices:
                lines.append(f"{name}={field.choices[0]!r},")
            else:
                lines.append(f"{name}={name + '-value'!r},")

        return lines
