"use client";

import { useEffect, useRef } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { queryKeys } from "@/lib/query-keys";
import { useSchedulesQuery } from "./queries/schedules";
import type { EmailSource, ScheduledTask, ScheduledTaskCreate } from "@/types";

const DEFAULT_TIMEZONE = "UTC";
const DEFAULT_TRIAGE_CRON = "0 8 * * *";
const TRIAGE_NAME = "Inbox triage";
const TRIAGE_DESCRIPTION = "Classify recent inbox messages and route job or finance items.";

function isTriageSchedule(task: ScheduledTask) {
  return task.schedule_kind === "pipeline" && task.pipeline_name === "email_triage";
}

function isLegacySyncSchedule(task: ScheduledTask) {
  return task.schedule_kind === "pipeline" && task.pipeline_name === "email_sync_jobs";
}

export function buildEmailTriageSchedulePayload(
  sources: EmailSource[],
  schedules: ScheduledTask[],
  timezone = DEFAULT_TIMEZONE
): ScheduledTaskCreate | null {
  const hasActiveSource = sources.some((source) => source.is_active);
  const hasExistingEmailSchedule = schedules.some(
    (task) => isTriageSchedule(task) || isLegacySyncSchedule(task)
  );
  if (!hasActiveSource) {
    return null;
  }
  if (hasExistingEmailSchedule) {
    return null;
  }

  return {
    name: TRIAGE_NAME,
    description: TRIAGE_DESCRIPTION,
    pipeline_name: "email_triage",
    cron_expression: DEFAULT_TRIAGE_CRON,
    timezone,
    enabled: true,
    color: "amber",
  };
}

export function useEnsureEmailTriageSchedule(sources: EmailSource[]) {
  const schedulesQuery = useSchedulesQuery();
  const queryClient = useQueryClient();
  const attemptedCreationRef = useRef(false);

  const createMutation = useMutation({
    mutationFn: (payload: ScheduledTaskCreate) => apiClient.post("/schedules", payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.schedules.all });
    },
    onError: () => {
      attemptedCreationRef.current = false;
    },
  });

  useEffect(() => {
    if (!schedulesQuery.data?.tasks) {
      return;
    }

    const payload = buildEmailTriageSchedulePayload(
      sources,
      schedulesQuery.data.tasks,
      DEFAULT_TIMEZONE
    );

    if (!payload || attemptedCreationRef.current || createMutation.isPending) {
      return;
    }

    attemptedCreationRef.current = true;
    createMutation.mutate(payload);
  }, [createMutation, schedulesQuery.data?.tasks, sources]);
}
