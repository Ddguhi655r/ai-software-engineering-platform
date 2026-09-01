import { ProjectOverview, ModulesCard, MilestonesCard, TasksCard, ArchitectureCard } from "../ai_builder";
import FileMapTree from "./FileMapTree";

/**
 * Renders an agent's output_data using the same display components
 * already built for the batch flow (ProjectOverview/ModulesCard/etc.) -
 * their prop shapes already match these exact data structures, so
 * there is no need to duplicate them here.
 */
function AgentOutputView({ agentName, outputData }) {
  if (!outputData) return null;

  switch (agentName) {
    case "ceo":
      return <ProjectOverview project={outputData} />;

    case "planner":
      return (
        <>
          <ModulesCard modules={outputData.modules} />
          <MilestonesCard milestones={outputData.milestones} />
          <TasksCard tasks={outputData.tasks} />
        </>
      );

    case "architecture":
      return <ArchitectureCard architecture={outputData} />;

    case "filemap":
      return <FileMapTree files={outputData} />;

    default:
      return null;
  }
}

export default AgentOutputView;
