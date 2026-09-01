from .base_validator import BaseValidator


class FileMapValidator(BaseValidator):
    """
    Validates the file map returned by FileMapPrompt, which is a plain
    JSON array (not wrapped in a {"files": [...]} object).
    """

    # Modules the scaffolder writes itself. A planned file under any of
    # these paths turns the module into a package that shadows it: with
    # both app/auth.py and app/auth/ present, Python imports the package
    # and "from app.auth import router" finds an empty __init__.py.
    #
    # A real run failed exactly this way, and the auto-fix engine then
    # regenerated main.py three times - repairing the importer while the
    # shadowing package sat untouched - until it ran out of attempts.
    SCAFFOLDED_MODULES = (
        "backend/app/auth",
        "backend/app/config",
        "backend/app/database",
        "backend/app/main",
        "backend/config/settings",
        "backend/config/urls",
        "backend/manage",
    )

    # Django registers its own apps under these labels, and a generated
    # app sharing one makes the whole project refuse to start:
    # "Application labels aren't unique, duplicates: auth". A real run
    # asked for a task manager "with tasks and users" and the planner
    # produced an app called auth.
    #
    # "accounts" and "common" are reserved too - the scaffolder writes
    # those itself, and a second app of the same name would collide the
    # same way.
    RESERVED_MODULES = {
        "auth": "authentication",
        "admin": "administration",
        "contenttypes": "content_types",
        "sessions": "user_sessions",
        "messages": "messaging",
        "staticfiles": "static_files",
        "sites": "site_config",
        "accounts": "user_accounts",
        "common": "shared",
        "config": "settings_module",
        "app": "core_app",
        "test": "testing",
    }

    REQUIRED_FIELDS = [
        "path",
        "generator",
        "module",
    ]

    @classmethod
    def _looks_like_entries(cls, value) -> bool:
        """A list whose members carry the fields a file map entry has."""
        return (
            isinstance(value, list)
            and bool(value)
            and all(isinstance(item, dict) for item in value)
            and any("path" in item for item in value)
        )

    @staticmethod
    def _from_path_keyed(data: dict):
        """
        Converts {"backend/a/models.py": {...}, ...} into a list.

        A real run returned the map keyed by path - a perfectly
        reasonable JSON shape, and one that carries the same
        information. The path becomes a field so the rest of the
        pipeline sees the list it expects.
        """

        looks_like_paths = all(
            isinstance(key, str) and ("/" in key or key.endswith((".py", ".jsx", ".js")))
            for key in data
        )
        if not (data and looks_like_paths):
            return None

        entries = []
        for path, value in data.items():
            if isinstance(value, dict):
                entry = dict(value)
                entry.setdefault("path", path)
            else:
                # Values that are just a description still give us the
                # path; the required-field check reports the rest.
                entry = {"path": path, "description": str(value)}
            entries.append(entry)

        return entries

    @classmethod
    def _unwrap(cls, data):
        """
        Finds the file list inside whatever the model wrapped it in.

        The prompt asks for a bare array; models return it under a key
        instead often enough that this killed two real runs. Guessing
        key names failed twice - the second attempt still missed - so
        this searches by shape rather than by name, which does not
        depend on predicting what a model will call it.
        """

        if cls._looks_like_entries(data):
            return data

        if not isinstance(data, dict):
            return data

        # A single entry, sent bare instead of in a list of one.
        if all(field in data for field in cls.REQUIRED_FIELDS):
            return [data]

        # Keyed by path rather than listed.
        keyed = cls._from_path_keyed(data)
        if keyed is not None:
            return keyed

        # One level down: {"files": [...]}, {"file_map": [...]}, or
        # whatever else it chose to call it.
        for value in data.values():
            if cls._looks_like_entries(value):
                return value

        # Two levels down: {"file_map": {"files": [...]}}.
        for value in data.values():
            if isinstance(value, dict):
                for inner in value.values():
                    if cls._looks_like_entries(inner):
                        return inner

        return data

    @classmethod
    def _shadows_a_scaffolded_module(cls, path: str) -> bool:
        """True when this file would turn a scaffolded module into a package."""
        normalised = str(path or "").replace("\\", "/").strip()
        return any(
            normalised.startswith(f"{owned}/") for owned in cls.SCAFFOLDED_MODULES
        )

    def validate(self, data):

        data = self._unwrap(data)

        if not isinstance(data, list):
            # Naming the keys makes the next failure diagnosable
            # instead of leaving "dict" as the only clue.
            shape = (
                f"object with keys {sorted(data)[:8]}"
                if isinstance(data, dict)
                else type(data).__name__
            )
            return {
                "success": False,
                "error": f"File map must be a list of file objects. Received {shape}.",
            }

        # The scaffolder already writes a full accounts app with JWT
        # auth over Django's built-in user, so a planned User entity has
        # nothing left to define. A real run produced
        # backend/authentication/models.py and the generator rejected it
        # with "Generated code is not a Django model" - correctly, since
        # there was no second user model to write - and then every file
        # importing User failed too.
        user_entities = {"user", "users", "account", "accounts", "auth_user"}
        redundant = [
            f for f in data
            if isinstance(f, dict)
            and str(f.get("entity") or "").strip().lower() in user_entities
        ]
        if redundant:
            data = [f for f in data if f not in redundant]

        # Dropped rather than rejected: the rest of the file map is
        # usually fine, and discarding a whole planning run over a few
        # misplaced entries costs far more than losing them.
        shadowing = [
            f for f in data
            if isinstance(f, dict) and self._shadows_a_scaffolded_module(f.get("path"))
        ]
        if shadowing:
            data = [f for f in data if f not in shadowing]

        # Renamed rather than dropped: the module carries real entities
        # the user asked for, and losing it would quietly deliver less
        # than they described. The path is rewritten with it so imports
        # and the contract stay consistent.
        for entry in data:
            if not isinstance(entry, dict):
                continue
            module = str(entry.get("module") or "").strip().lower()
            replacement = self.RESERVED_MODULES.get(module)
            if not replacement:
                continue
            entry["module"] = replacement
            path = str(entry.get("path") or "").replace("\\", "/")
            entry["path"] = path.replace(f"/{module}/", f"/{replacement}/")

        for file in data:

            if not isinstance(file, dict):
                return {
                    "success": False,
                    "error": "Each file map entry must be an object.",
                }

            for field in self.REQUIRED_FIELDS:

                if field not in file:
                    return {
                        "success": False,
                        "error": f"Missing field '{field}' in file map entry: {file}",
                    }

        return {
            "success": True,
            "data": data,
        }
