from ai_core.prompts.base_prompt import BasePrompt


class ReviewPrompt(BasePrompt):
    """
    Prompt for the Code Reviewer Agent.

    Reviews an already-generated file in the context of the files it
    depends on, and returns an improved version. The reviewer sees real
    sibling source (not a description), so it can catch mismatches a
    generator working on one file in isolation cannot.
    """

    def build(self, file_info, code: str, context_sources: dict, entity_spec: str = "") -> str:

        context_block = "\n\n".join(
            f"--- {name} ---\n{source}"
            for name, source in context_sources.items()
            if source
        ) or "(no related files)"

        return f"""
{self.system()}

You are a Senior Django/DRF code reviewer performing a final quality pass.

File under review: {file_info.path}
Module: {file_info.module}
Entity: {file_info.entity}

Intended data design:

{entity_spec or "(not specified)"}

Related files in this project (already generated - do not contradict them):

{context_block}

Current content of {file_info.path}:

{code}

Review it for these specific problems and return an improved version:

- Fields or attributes that don't exist on the referenced model
- Missing select_related()/prefetch_related() on querysets that traverse
  ForeignKeys (N+1 queries)
- Missing db_index on fields that are filtered, searched or ordered by
- Serializers using "__all__" instead of an explicit field list
- Validation from the data design that isn't actually enforced
- Missing on_delete, related_name, or null/blank where they matter
- Business logic that is obviously wrong or contradicts the data design
- Anything referencing a file or symbol that does not exist above

Hard rules:

- Keep the SAME class names, file structure and imports that already work.
  Renaming anything breaks other files in this project.
- Do not add imports for local files that are not shown above.
- Do not introduce new libraries beyond Django, DRF and what's imported.
- If the file is already correct, return it UNCHANGED.

Return ONLY the complete Python file. No markdown. No explanation.
"""
