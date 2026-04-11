import { ProfileSelectField } from "@/components/shared/jobs/profile-select-field";
import {
  Badge,
  Button,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  Input,
  Label,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
  Switch,
  Textarea,
} from "@/components/ui";
import type {
  AgentTaskTypeInfo,
  PipelineInfo,
  ScheduledTask,
  ScheduledTaskCreate,
  ScheduleKind,
} from "@/types";
import { EVENT_COLORS, describeCron } from "./schedule-utils";

const DEFAULT_AGENT_TASK_INPUTS: Record<string, Record<string, unknown>> = {
  "jobs.search": {
    search_terms: "",
    max_results: 25,
  },
  "jobs.analyze": {
    max_jobs_per_run: 10,
  },
};

function getDefaultAgentTaskInputs(
  taskType: string | null | undefined
): Record<string, unknown> | null {
  if (!taskType) {
    return null;
  }

  return { ...(DEFAULT_AGENT_TASK_INPUTS[taskType] ?? {}) };
}

interface ScheduleFormDialogProps {
  open: boolean;
  editingTask: ScheduledTask | null;
  formData: ScheduledTaskCreate;
  pipelines: PipelineInfo[];
  agentTaskTypes: AgentTaskTypeInfo[];
  isLoading: boolean;
  setOpen: (open: boolean) => void;
  setFormData: (data: ScheduledTaskCreate) => void;
  onSubmit: () => void;
}

export function ScheduleFormDialog({
  open,
  editingTask,
  formData,
  pipelines,
  agentTaskTypes,
  isLoading,
  setOpen,
  setFormData,
  onSubmit,
}: ScheduleFormDialogProps) {
  const scheduleKind: ScheduleKind = formData.schedule_kind ?? "pipeline";
  const selectedTaskType =
    agentTaskTypes.find((taskType) => taskType.task_type === formData.agent_task_type) ?? null;
  const searchTerms =
    typeof formData.input_params?.search_terms === "string"
      ? formData.input_params.search_terms
      : "";
  const maxResults =
    typeof formData.input_params?.max_results === "number" ? formData.input_params.max_results : 25;
  const maxJobsPerRun =
    typeof formData.input_params?.max_jobs_per_run === "number"
      ? formData.input_params.max_jobs_per_run
      : 10;

  const updateInputParam = (key: string, value: unknown) => {
    setFormData({
      ...formData,
      input_params: {
        ...(formData.input_params ?? {}),
        [key]: value,
      },
    });
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="max-h-[90vh] overflow-y-auto overscroll-contain sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{editingTask ? "Edit Schedule" : "Create Schedule"}</DialogTitle>
          <DialogDescription>
            {editingTask
              ? "Update the scheduled task settings"
              : "Schedule internal pipelines or external agent work"}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="name">Name *</Label>
            <Input
              id="name"
              placeholder="Daily jobs search"
              value={formData.name}
              onChange={(event) => setFormData({ ...formData, name: event.target.value })}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <Textarea
              id="description"
              placeholder="Optional description"
              value={formData.description || ""}
              onChange={(event) => setFormData({ ...formData, description: event.target.value })}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="schedule-kind">Kind *</Label>
            <Select
              value={scheduleKind}
              onValueChange={(value) => {
                const nextKind = value as ScheduleKind;
                if (nextKind === "pipeline") {
                  setFormData({
                    ...formData,
                    schedule_kind: "pipeline",
                    pipeline_name: formData.pipeline_name ?? "",
                    agent_task_type: null,
                    input_params: null,
                  });
                  return;
                }

                const nextTaskType =
                  formData.agent_task_type ?? agentTaskTypes[0]?.task_type ?? null;
                setFormData({
                  ...formData,
                  schedule_kind: "agent_task",
                  pipeline_name: null,
                  agent_task_type: nextTaskType,
                  input_params: getDefaultAgentTaskInputs(nextTaskType),
                });
              }}
            >
              <SelectTrigger id="schedule-kind">
                <SelectValue placeholder="Select schedule kind" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="pipeline">Pipeline</SelectItem>
                <SelectItem value="agent_task">Agent Task</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {scheduleKind === "pipeline" ? (
            <div className="space-y-2">
              <Label htmlFor="pipeline">Pipeline *</Label>
              <Select
                value={formData.pipeline_name || undefined}
                onValueChange={(value) => setFormData({ ...formData, pipeline_name: value })}
              >
                <SelectTrigger id="pipeline">
                  <SelectValue placeholder="Select a pipeline" />
                </SelectTrigger>
                <SelectContent>
                  {pipelines.map((pipeline) => (
                    <SelectItem key={pipeline.name} value={pipeline.name}>
                      {pipeline.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          ) : (
            <div className="space-y-4 rounded-lg border p-4">
              <div className="space-y-2">
                <Label htmlFor="agent-task-type">Agent Task *</Label>
                <Select
                  value={formData.agent_task_type || undefined}
                  onValueChange={(value) =>
                    setFormData({
                      ...formData,
                      agent_task_type: value,
                      input_params: getDefaultAgentTaskInputs(value),
                    })
                  }
                >
                  <SelectTrigger id="agent-task-type">
                    <SelectValue
                      placeholder={
                        agentTaskTypes.length > 0
                          ? "Select an agent task"
                          : "No agent task types available"
                      }
                    />
                  </SelectTrigger>
                  <SelectContent>
                    {agentTaskTypes.map((taskType) => (
                      <SelectItem key={taskType.task_type} value={taskType.task_type}>
                        {taskType.task_type}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {selectedTaskType && (
                <div className="bg-muted/40 space-y-3 rounded-md border p-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="secondary">{selectedTaskType.area ?? "agent"}</Badge>
                    <Badge variant="outline">{selectedTaskType.required_scope}</Badge>
                  </div>
                  <p className="text-muted-foreground text-sm">{selectedTaskType.description}</p>
                </div>
              )}

              {formData.agent_task_type === "jobs.search" && (
                <div className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="jobs-search-terms">Search Terms *</Label>
                    <Input
                      id="jobs-search-terms"
                      placeholder="senior backend engineer remote"
                      value={searchTerms}
                      onChange={(event) => updateInputParam("search_terms", event.target.value)}
                    />
                  </div>

                  <ProfileSelectField
                    id="jobs-search-profile"
                    value={
                      typeof formData.input_params?.profile_id === "string"
                        ? formData.input_params.profile_id
                        : undefined
                    }
                    onChange={(value) => updateInputParam("profile_id", value ?? null)}
                    description="Optional profile to associate with discovered jobs."
                  />

                  <div className="space-y-2">
                    <Label htmlFor="jobs-search-max-results">Max Results</Label>
                    <Input
                      id="jobs-search-max-results"
                      type="number"
                      min={1}
                      max={100}
                      value={maxResults}
                      onChange={(event) =>
                        updateInputParam(
                          "max_results",
                          Number.parseInt(event.target.value, 10) || 25
                        )
                      }
                    />
                  </div>
                </div>
              )}

              {formData.agent_task_type === "jobs.analyze" && (
                <div className="space-y-2">
                  <Label htmlFor="jobs-analyze-max-jobs">Max Jobs Per Run</Label>
                  <Input
                    id="jobs-analyze-max-jobs"
                    type="number"
                    min={1}
                    max={50}
                    value={maxJobsPerRun}
                    onChange={(event) =>
                      updateInputParam(
                        "max_jobs_per_run",
                        Number.parseInt(event.target.value, 10) || 10
                      )
                    }
                  />
                  <p className="text-muted-foreground text-xs">
                    The app will include only currently eligible jobs that still need
                    application-page analysis.
                  </p>
                </div>
              )}
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="cron">Cron Expression *</Label>
            <Input
              id="cron"
              placeholder="0 9 * * 1"
              value={formData.cron_expression}
              onChange={(event) =>
                setFormData({ ...formData, cron_expression: event.target.value })
              }
              className="font-mono"
            />
            {describeCron(formData.cron_expression) ? (
              <p className="text-xs text-emerald-600 dark:text-emerald-400">
                {describeCron(formData.cron_expression)}
              </p>
            ) : (
              <p className="text-muted-foreground text-xs">
                Format: minute hour day-of-month month day-of-week (e.g., <code>0 9 * * 1</code> =
                every Monday at 9am)
              </p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="timezone">Timezone</Label>
            <Select
              value={formData.timezone}
              onValueChange={(value) => setFormData({ ...formData, timezone: value })}
            >
              <SelectTrigger id="timezone">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="America/Los_Angeles">Pacific Time</SelectItem>
                <SelectItem value="America/Denver">Mountain Time</SelectItem>
                <SelectItem value="America/Chicago">Central Time</SelectItem>
                <SelectItem value="America/New_York">Eastern Time</SelectItem>
                <SelectItem value="UTC">UTC</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label>Color</Label>
            <div className="flex gap-2">
              {EVENT_COLORS.map((color) => (
                <button
                  key={color}
                  type="button"
                  className={`h-8 w-8 rounded-full border-2 transition-all ${
                    formData.color === color ? "border-foreground scale-110" : "border-transparent"
                  }`}
                  style={{
                    backgroundColor: `var(--color-${color}-500, #${
                      color === "sky"
                        ? "0ea5e9"
                        : color === "amber"
                          ? "f59e0b"
                          : color === "violet"
                            ? "8b5cf6"
                            : color === "rose"
                              ? "f43f5e"
                              : color === "emerald"
                                ? "10b981"
                                : "f97316"
                    })`,
                  }}
                  onClick={() => setFormData({ ...formData, color })}
                />
              ))}
            </div>
          </div>

          <div className="flex items-center justify-between">
            <Label htmlFor="enabled">Enabled</Label>
            <Switch
              id="enabled"
              checked={formData.enabled ?? true}
              onCheckedChange={(checked) => setFormData({ ...formData, enabled: checked })}
            />
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>
            Cancel
          </Button>
          <Button onClick={onSubmit} disabled={isLoading}>
            {editingTask ? "Update" : "Create"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
