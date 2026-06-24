import { Brain, CheckCircle2, FileText, PenLine, Search, UserRound } from "lucide-react";
import AgentNode from "./AgentNode.jsx";
import ProgressRail from "./ProgressRail.jsx";

const nodes = [
  {
    id: "query",
    role: "User Query",
    icon: UserRound,
    summary: "Input question or research task from the user.",
    output: "query",
  },
  {
    id: "supervisor",
    role: "Supervisor",
    icon: Brain,
    summary: "Routes execution based on shared state and completion criteria.",
    output: "route_history",
  },
  {
    id: "researcher",
    role: "Researcher",
    icon: Search,
    summary: "Collects sources and creates grounded research notes.",
    output: "research_notes",
  },
  {
    id: "analyst",
    role: "Analyst",
    icon: FileText,
    summary: "Evaluates evidence, risks, trade-offs, and missing context.",
    output: "analysis_notes",
  },
  {
    id: "writer",
    role: "Writer",
    icon: PenLine,
    summary: "Composes final answer with visible source references.",
    output: "final_answer",
  },
  {
    id: "done",
    role: "Final Answer",
    icon: CheckCircle2,
    summary: "Workflow reaches a user-facing answer and stops.",
    output: "done",
  },
];

export default function WorkflowCanvas({ result, running }) {
  const activeRoute = result?.multi_agent?.route_history || [];
  const completed = result && !running;

  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_260px]">
      <div className="space-y-3">
        {nodes.map((node, index) => (
          <div key={node.id}>
            <AgentNode
              node={node}
              index={index}
              running={running}
              completed={completed}
              active={running ? index <= 3 : completed}
              route={activeRoute}
              result={result}
            />
            {index < nodes.length - 1 && (
              <div className="mx-8 flex h-7 items-center">
                <div className="h-full w-px bg-gradient-to-b from-primary/80 to-success/50" />
                <div className="ml-3 h-px flex-1 bg-white/10" />
              </div>
            )}
          </div>
        ))}
      </div>
      <ProgressRail running={running} result={result} />
    </div>
  );
}
