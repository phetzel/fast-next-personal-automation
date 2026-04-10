"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { queryKeys } from "@/lib/query-keys";
import type { AgentTaskTypeListResponse } from "@/types";

export function useAgentTaskTypesQuery() {
  return useQuery({
    queryKey: queryKeys.agentTasks.taskTypes(),
    queryFn: () => apiClient.get<AgentTaskTypeListResponse>("/integrations/agents/task-types"),
  });
}
