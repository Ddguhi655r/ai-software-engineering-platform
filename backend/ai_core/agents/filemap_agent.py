from __future__ import annotations

from ai_core.models import FileModel
from ai_core.validators import FileMapValidator

from ai_core.agents.base_agent import BaseAgent
from ai_core.agents.filemap_augmenter import FileMapAugmenter
from ai_core.codegen.project_graph import ProjectGraphBuilder
from ai_core.codegen.file_splitter import FileSplitter
from ai_core.prompts import FileMapPrompt
from ai_core.engine import task_budgets


class FileMapAgent(BaseAgent):
    """
    Produces the File Map - the single source of truth for what gets
    generated. Beyond parsing the AI's response, this agent is also
    where the File Map is made *complete and self-consistent* before any
    code generation starts:

      1. FileMapAugmenter drops any unsupported/speculative generator
         request and fills in any standard file (models/serializers/
         views/urls) the AI forgot for a module.
      2. ProjectGraphBuilder computes, purely in Python, the exact
         symbol name each file must define and the exact closed set of
         local imports each file is allowed to use - and topologically
         orders the File Map so nothing is generated before what it
         depends on. This is what CodeGenerator and every BackendPrompt
         builder consume, instead of letting the AI invent names/imports
         independently per file.
    """

    @property
    def name(self):
        return "File Map Agent"

    def execute(self, state):

        prompt = FileMapPrompt()

        result = self.engine.generate_json(
            max_tokens=task_budgets.filemap(),  # FileMap output is bounded - don't reserve more
            system_prompt=prompt.system(),
            user_prompt=prompt.build(
                state.project,
                state.plan,
                state.architecture,
            ),
        )

        if not result["success"]:
            raise RuntimeError(result["error"])

        validation = FileMapValidator().validate(result["data"])

        if not validation["success"]:
            raise RuntimeError(f"Invalid file map data: {validation['error']}")

        file_map = [FileModel.from_dict(item) for item in validation["data"]]

        augmented_file_map, notes = FileMapAugmenter().augment(file_map)
        for note in notes:
            state.log(f"[FileMap] {note}")

        # A module designed with several entities becomes one file per
        # entity. Done here, at planning time, each generated file gets a
        # focused contract and stays within a comfortable token budget -
        # splitting after generation would break imports other files
        # already contain.
        augmented_file_map, split_notes = FileSplitter().plan_splits(
            augmented_file_map, state.architecture
        )
        for note in split_notes:
            state.log(f"[FileMap] {note}")

        graph_builder = ProjectGraphBuilder()
        state.file_map = graph_builder.topological_order(augmented_file_map)
        state.file_contracts = graph_builder.build(state.file_map, state.architecture)

        state.set_progress(80)

        return state
