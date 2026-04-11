import Link from "next/link";
import { EmptyState } from "@/components/shared/feedback";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Skeleton } from "@/components/ui";
import { ROUTES } from "@/lib/constants";
import { formatRelativeTime } from "@/lib/formatters";
import type { EmailTriageStats } from "@/types";
import { AlertCircle, ArrowRight, Briefcase, ClipboardList, Inbox, Sparkles } from "lucide-react";

interface LatestInboxRunPanelProps {
  stats: EmailTriageStats | null;
  isLoading: boolean;
  sourcesCount: number;
}

const BUCKET_LABELS: Record<string, string> = {
  jobs: "Jobs",
  finance: "Finance",
  review: "Review",
  newsletter: "Newsletters",
  notifications: "Notifications",
  now: "Now",
  done: "Done",
};

export function LatestInboxRunPanel({ stats, isLoading, sourcesCount }: LatestInboxRunPanelProps) {
  const lastRun = stats?.last_run ?? null;
  const bucketEntries = Object.entries(lastRun?.bucket_counts ?? {})
    .filter(([, count]) => count > 0)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-amber-500" />
          Latest Inbox Pass
        </CardTitle>
        <Button variant="ghost" size="sm" asChild>
          <Link href={ROUTES.EMAIL_TRIAGE}>
            Open triage
            <ArrowRight className="ml-1 h-4 w-4" />
          </Link>
        </Button>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="space-y-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <Skeleton key={index} className="h-16 rounded-lg" />
            ))}
          </div>
        ) : lastRun === null ? (
          <EmptyState
            icon={AlertCircle}
            title="No inbox passes yet"
            description={
              sourcesCount === 0
                ? "Connect an email account to start processing inbox messages."
                : "Run inbox processing to classify recent Gmail messages."
            }
          />
        ) : (
          <div className="space-y-4">
            <div className="flex items-start justify-between gap-4 rounded-lg border p-4">
              <div className="space-y-1">
                <p className="font-medium">Last successful run</p>
                <p className="text-muted-foreground text-sm">
                  {lastRun.completed_at
                    ? formatRelativeTime(lastRun.completed_at)
                    : formatRelativeTime(lastRun.started_at)}
                </p>
              </div>
              <div className="grid grid-cols-3 gap-3 text-sm">
                <div className="rounded-lg border px-3 py-2">
                  <p className="text-muted-foreground">Scanned</p>
                  <p className="mt-1 font-semibold">{lastRun.messages_scanned}</p>
                </div>
                <div className="rounded-lg border px-3 py-2">
                  <p className="text-muted-foreground">Triaged</p>
                  <p className="mt-1 font-semibold">{lastRun.messages_triaged}</p>
                </div>
                <div className="rounded-lg border px-3 py-2">
                  <p className="text-muted-foreground">Needs review</p>
                  <p className="mt-1 font-semibold">{stats?.review_count ?? 0}</p>
                </div>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg border p-4">
                <div className="flex items-center gap-2">
                  <Briefcase className="h-4 w-4 text-cyan-500" />
                  <p className="font-medium">Job Emails</p>
                </div>
                <p className="mt-3 text-2xl font-semibold">{stats?.by_bucket.jobs ?? 0}</p>
              </div>
              <div className="rounded-lg border p-4">
                <div className="flex items-center gap-2">
                  <ClipboardList className="h-4 w-4 text-orange-500" />
                  <p className="font-medium">Review Queue</p>
                </div>
                <p className="mt-3 text-2xl font-semibold">{stats?.review_count ?? 0}</p>
              </div>
              <div className="rounded-lg border p-4">
                <div className="flex items-center gap-2">
                  <Inbox className="h-4 w-4 text-emerald-500" />
                  <p className="font-medium">Cleanup Candidates</p>
                </div>
                <p className="mt-3 text-2xl font-semibold">{stats?.unsubscribe_count ?? 0}</p>
              </div>
            </div>

            {bucketEntries.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {bucketEntries.map(([bucket, count]) => (
                  <Badge key={bucket} variant="secondary">
                    {BUCKET_LABELS[bucket] ?? bucket}: {count}
                  </Badge>
                ))}
              </div>
            ) : null}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
