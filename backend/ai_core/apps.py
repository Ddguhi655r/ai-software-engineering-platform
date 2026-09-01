from django.apps import AppConfig


class AiCoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "ai_core"
    verbose_name = "AI Core Engine"

    def ready(self):
        # ORM models live in ai_core.db (not ai_core.models, which is the
        # agents' dataclass package). Importing them here registers them
        # with Django's app registry so migrations are detected.
        from ai_core.db import models  # noqa: F401

        self._schedule_auto_migrate()

    @staticmethod
    def _schedule_auto_migrate():
        """
        Applies pending migrations automatically when running the dev
        server.

        This platform is distributed without a database file (as it
        should be), so a freshly downloaded copy has no tables and every
        request fails with "no such table" until the user manually runs
        `manage.py migrate`. Doing it automatically removes that entirely
        avoidable failure.

        Deliberately restricted: only under DEBUG, and only for
        `runserver` - never in production, and never while running
        migrate/makemigrations/test themselves. The actual work is
        deferred to a background thread so no database query happens
        during app initialization (which Django warns about).
        """

        import os
        import sys
        import threading

        from django.conf import settings

        if not getattr(settings, "DEBUG", False):
            return

        if "runserver" not in sys.argv:
            return

        # The autoreloader runs ready() twice; only act in the child
        # process that actually serves requests.
        if os.environ.get("RUN_MAIN") != "true":
            return

        def run_migrations():
            try:
                from django.core.management import call_command
                from django.db import connection
                from django.db.migrations.executor import MigrationExecutor

                executor = MigrationExecutor(connection)
                targets = executor.loader.graph.leaf_nodes()

                if executor.migration_plan(targets):
                    print("Applying pending database migrations...")
                    call_command("migrate", interactive=False, verbosity=1)
                    print("Database is up to date.")

            except Exception as ex:  # pragma: no cover - diagnostic path
                print(
                    f"\nCould not apply migrations automatically ({ex}).\n"
                    f"Please stop the server and run: python manage.py migrate\n"
                )

        threading.Thread(target=run_migrations, daemon=False).start()
