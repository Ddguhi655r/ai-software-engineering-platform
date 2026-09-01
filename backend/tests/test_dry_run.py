from unittest.mock import patch

from django.test import SimpleTestCase


class DryRunTests(SimpleTestCase):
    """
    Every failure in this project has been one of two kinds: the
    provider refused, or the pipeline broke. From outside they look
    identical, and testing the second used to cost a day's free quota
    getting past the first.
    """

    def test_the_whole_pipeline_runs_with_no_network_at_all(self):
        """
        The guarantee that makes this useful. It is asserted rather than
        assumed because the first version of the switch was thread-local
        and the parallel code generator runs in worker threads, so a
        "dry" run reached the network on its very first test.
        """
        import requests

        from ai_core.dryrun.context import dry_run
        from ai_core.orchestrator import AIOrchestrator

        def blocked(*args, **kwargs):
            raise AssertionError("A dry run must not touch the network.")

        with patch.object(requests, "post", blocked), patch.object(
            requests, "get", blocked
        ):
            with dry_run():
                orchestrator = AIOrchestrator()
                state = orchestrator.plan_only("Dry run pipeline check")
                state = orchestrator.generate_from_state(state)

        scores = (state.verification_report or {}).get("category_scores", {})

        # cross_file is only checked where the JSX parser can run. It
        # shells out to Node, and CI's backend job installs Python only,
        # so React files go unparsed and the score lands at 68 - a fact
        # about the runner, not a defect in the pipeline. Asserting 100
        # there failed a build that was working.
        import shutil

        checked = ["syntax", "imports", "dependencies"]
        if shutil.which("node"):
            checked.append("cross_file")

        for category in checked:
            self.assertEqual(
                scores.get(category), 100.0,
                f"{category} should pass offline; got {scores.get(category)}",
            )

    def test_worker_threads_inherit_the_mode(self):
        """
        Code generation runs in parallel threads. A flag set only on the
        request thread is invisible to them.
        """
        import threading

        from ai_core.dryrun.context import active, dry_run

        seen = []

        def worker():
            seen.append(active())

        with dry_run():
            thread = threading.Thread(target=worker)
            thread.start()
            thread.join()

        self.assertEqual(seen, [True])

    def test_the_mode_is_off_again_afterwards(self):
        from ai_core.dryrun.context import active, dry_run

        with dry_run():
            self.assertTrue(active())

        self.assertFalse(active())

    def test_auto_fix_stands_down_during_a_dry_run(self):
        """
        Auto-fix is an AI repair step. A rehearsal is only useful if a
        defect shows up rather than being quietly patched over.
        """
        from ai_core.dryrun.context import dry_run
        from ai_core.verification.auto_fix_engine import AutoFixEngine

        with dry_run():
            self.assertTrue(AutoFixEngine().disabled)

        self.assertFalse(AutoFixEngine().disabled)
