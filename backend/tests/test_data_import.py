from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class DataImportTests(TestCase):
    """
    Most systems replace a spreadsheet rather than nothing, so the
    columns the client already keeps are the specification. Reading them
    beats describing them and hoping the planner guesses the same names.
    """

    def _upload(self, name, content):
        return self.client.post(
            "/api/ai/inspect-data/",
            {"files": SimpleUploadedFile(name, content, content_type="text/csv")},
        )

    def test_columns_become_fields_with_inferred_types(self):
        csv = (
            b"Student ID,Email,Date of Birth,Credits,Fee Paid\n"
            + b"".join(
                b"S%03d,s%d@uni.edu,2003-04-%02d,%d,yes\n" % (i, i, (i % 28) + 1, 60 + i)
                for i in range(1, 15)
            )
        )
        response = self._upload("students.csv", csv)
        self.assertEqual(response.status_code, 200)

        entity = response.json()["entities"][0]
        types = {f["name"]: f["type"] for f in entity["fields"]}

        self.assertEqual(types["email"], "email")
        self.assertEqual(types["date_of_birth"], "date")
        self.assertEqual(types["credits"], "integer")
        self.assertEqual(types["fee_paid"], "boolean")
        print("\n  inferred:", types)

    def test_a_small_sample_does_not_claim_uniqueness(self):
        """
        In a four-row sample every score is distinct, which says nothing
        about the column. A unique constraint built on that rejects the
        client's own data on the next import.
        """
        csv = b"Name,Score\nA,10\nB,20\nC,30\nD,40\n"
        entity = self._upload("scores.csv", csv).json()["entities"][0]

        self.assertFalse(any(f["unique"] for f in entity["fields"]))
        print("  small sample claims no uniqueness")

    def test_repeated_values_become_a_choice_field(self):
        csv = b"Status\n" + b"".join(
            [b"active\n", b"suspended\n"] * 5
        )
        entity = self._upload("status.csv", csv).json()["entities"][0]
        status = entity["fields"][0]

        self.assertEqual(status["type"], "choice")
        self.assertEqual(sorted(status["choices"]), ["active", "suspended"])
        print("  choices detected:", status["choices"])

    def test_a_non_utf8_export_is_still_readable(self):
        """Excel on Windows frequently exports cp1256 or latin-1."""
        csv = "Name,City\nAhmad,Cyberjaya\nJosé,São Paulo\n".encode("latin-1")
        response = self._upload("clients.csv", csv)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["entities"])
        print("  non-UTF-8 file read without error")

    def test_semicolon_separated_files_are_handled(self):
        csv = b"Name;Age\nAhmad;21\nSiti;22\nRajesh;23\n"
        entity = self._upload("semi.csv", csv).json()["entities"][0]

        self.assertEqual([f["name"] for f in entity["fields"]], ["name", "age"])
        print("  semicolon delimiter detected")

    def test_messy_headings_become_usable_field_names(self):
        csv = b"Student ID#,Full  Name,GPA (2024),2nd Contact\nS1,A,3.1,x\n"
        entity = self._upload("messy.csv", csv).json()["entities"][0]

        names = [f["name"] for f in entity["fields"]]
        self.assertEqual(names, ["student_id", "full_name", "gpa_2024", "field_2nd_contact"])
        print("  cleaned headings:", names)

    def test_an_unreadable_file_does_not_discard_the_readable_ones(self):
        response = self.client.post(
            "/api/ai/inspect-data/",
            {
                "files": [
                    SimpleUploadedFile("good.csv", b"Name\nA\nB\n", content_type="text/csv"),
                    SimpleUploadedFile("empty.csv", b"", content_type="text/csv"),
                ]
            },
        )
        body = response.json()

        self.assertTrue(body["success"])
        self.assertEqual(len(body["entities"]), 1)
        self.assertTrue(body["problems"])
        print("  one bad file reported, the good one kept")

    def test_no_files_is_a_clear_error(self):
        response = self.client.post("/api/ai/inspect-data/", {})
        self.assertEqual(response.status_code, 400)
        print("  empty upload ->", response.status_code)

    def test_client_records_are_never_stored(self):
        """
        Only the structure is needed to design a schema, and the rows may
        be personal, so nothing is written to the database.
        """
        from ai_core.db import GenerationSession, KnowledgeDocument

        before = (GenerationSession.objects.count(), KnowledgeDocument.objects.count())
        self._upload("patients.csv", b"Name,Diagnosis\nAhmad,flu\nSiti,cold\n")
        after = (GenerationSession.objects.count(), KnowledgeDocument.objects.count())

        self.assertEqual(before, after)
        print("  nothing persisted from the upload")


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class DetectedColumnsReachThePlannerTests(TestCase):
    """
    Reading a client's file is pointless if the planner never sees it.
    """

    def test_the_idea_sent_to_the_agents_names_the_real_columns(self):
        from unittest.mock import patch

        captured = {}

        def fake_plan_only(self, idea, state=None):
            # Capture the prompt and return the state untouched: raising
            # here would surface as a 500 and hide what we came to check.
            captured["idea"] = idea
            return state

        payload = {
            "idea": "System for the registrar",
            "known_entities": [
                {
                    "name": "student",
                    "fields": [
                        {"name": "national_id", "type": "string", "unique": True,
                         "required": True},
                        {"name": "status", "type": "choice",
                         "choices": ["active", "graduated"]},
                    ],
                }
            ],
        }

        with patch(
            "ai_core.orchestrator.AIOrchestrator.plan_only", fake_plan_only
        ):
            self.client.post(
                "/api/ai/plan/", payload, content_type="application/json"
            )

        idea = captured.get("idea", "")
        print("\n  prompt sent to the agents:\n")
        for line in idea.split("\n"):
            print("   ", line)

        self.assertIn("national_id", idea)
        self.assertIn("status", idea)
        self.assertIn("active", idea)
        self.assertIn("System for the registrar", idea)

    def test_an_idea_with_no_upload_is_unchanged(self):
        from unittest.mock import patch

        captured = {}

        def fake_plan_only(self, idea, state=None):
            captured["idea"] = idea
            return state

        with patch("ai_core.orchestrator.AIOrchestrator.plan_only", fake_plan_only):
            self.client.post(
                "/api/ai/plan/", {"idea": "Plain idea"}, content_type="application/json"
            )

        self.assertEqual(captured.get("idea"), "Plain idea")
        print("  idea without an upload is untouched")
