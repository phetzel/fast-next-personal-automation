"use client";

import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  useEmailSourcesQuery,
  useEmailStatsQuery,
  useRunEmailTriageMutation,
} from "@/hooks/queries/email";
import { queryKeys } from "@/lib/query-keys";

export function useEmailOverviewScreen() {
  const queryClient = useQueryClient();
  const sourcesQuery = useEmailSourcesQuery();
  const statsQuery = useEmailStatsQuery();
  const triageMutation = useRunEmailTriageMutation();

  return {
    sources: sourcesQuery.data ?? [],
    stats: statsQuery.data ?? null,
    isLoading:
      sourcesQuery.isLoading ||
      sourcesQuery.isFetching ||
      statsQuery.isLoading ||
      statsQuery.isFetching,
    isProcessing: triageMutation.isPending,
    handleProcessInbox: async () => {
      try {
        const result = await triageMutation.mutateAsync({});
        await queryClient.invalidateQueries({ queryKey: queryKeys.email.all });
        toast.success(`Processed ${result.messages_triaged} inbox messages`);
        return result;
      } catch (error) {
        toast.error(error instanceof Error ? error.message : "Failed to process inbox");
        return null;
      }
    },
  };
}
