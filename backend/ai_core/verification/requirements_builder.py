from __future__ import annotations

# Base requirements every scaffolded backend already needs (kept in sync
# with ai_core.managers.project_scaffolder).
BASE_REQUIREMENTS = [
    "Django>=5.0,<6.1",
    "djangorestframework>=3.15",
    # Always required: ProjectScaffolder generates a JWT-authenticated
    # accounts app in every project, so this is a guaranteed dependency
    # rather than one that merely happens to be detected from imports.
    "djangorestframework-simplejwt>=5.3",
    "django-cors-headers>=4.4",
    "python-dotenv>=1.0",
]


class RequirementsBuilder:
    """
    Builds the final requirements.txt content from the base platform
    requirements plus every external package actually detected by
    ImportAnalyzer - not a fixed guess, not AI-generated (deterministic
    and always accurate to what the code actually imports).
    """

    def build(self, external_packages: set[str]) -> str:

        base_names = {req.split(">=")[0].split("==")[0].lower() for req in BASE_REQUIREMENTS}

        extra = sorted(
            package
            for package in external_packages
            if package.lower() not in base_names
        )

        lines = list(BASE_REQUIREMENTS) + extra

        return "\n".join(lines) + "\n"
