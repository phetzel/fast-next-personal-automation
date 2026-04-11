"use client";

import { StatPill } from "@/components/shared/navigation";
import { Skeleton } from "@/components/ui";
import { ROUTES } from "@/lib/constants";
import { formatRelativeTime } from "@/lib/formatters";
import type { EmailTriageStats } from "@/types";
import {
  AlertCircle,
  Briefcase,
  CheckCircle,
  ClipboardList,
  Mail,
  Server,
  Sparkles,
} from "lucide-react";
import { AreaOverviewCardShell } from "./area-overview-card-shell";

interface EmailAreaCardProps {
  stats: EmailTriageStats | null;
  sourcesCount: number;
  loading: boolean;
}

function getEmailStatusDisplay(stats: EmailTriageStats | null) {
  if (!stats?.last_run) {
    return { icon: AlertCircle, color: "text-muted-foreground", label: "No inbox passes yet" };
  }

  return { icon: CheckCircle, color: "text-green-500", label: "Last inbox pass successful" };
}

export function EmailAreaCard({ stats, sourcesCount, loading }: EmailAreaCardProps) {
  const status = getEmailStatusDisplay(stats);
  const StatusIcon = status.icon;

  return (
    <AreaOverviewCardShell
      href={ROUTES.EMAIL}
      title="Email"
      description="Inbox triage and routing"
      icon={Mail}
      tone="blue"
      stats={
        loading ? (
          <div className="grid grid-cols-4 gap-3">
            {Array.from({ length: 4 }).map((_, index) => (
              <Skeleton key={index} className="h-14 rounded-lg" />
            ))}
          </div>
        ) : stats ? (
          <div className="grid grid-cols-4 gap-3">
            <StatPill
              icon={Server}
              label="Sources"
              value={sourcesCount}
              tone="blue"
              highlight={sourcesCount === 0}
            />
            <StatPill icon={Sparkles} label="Triaged" value={stats.total_triaged} tone="green" />
            <StatPill
              icon={ClipboardList}
              label="Review"
              value={stats.review_count}
              tone="amber"
              highlight={stats.review_count > 0}
            />
            <StatPill
              icon={Briefcase}
              label="Job Emails"
              value={stats.by_bucket.jobs ?? 0}
              tone="cyan"
              highlight={(stats.by_bucket.jobs ?? 0) > 0}
            />
          </div>
        ) : (
          <div className="py-4 text-center">
            <p className="text-muted-foreground text-sm">No stats available</p>
          </div>
        )
      }
      footer={
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <StatusIcon className={`h-4 w-4 ${status.color}`} />
            <span className="text-muted-foreground">
              {stats?.last_run
                ? `Last inbox pass ${formatRelativeTime(stats.last_run.completed_at ?? stats.last_run.started_at)}`
                : status.label}
            </span>
          </div>
          {sourcesCount === 0 ? (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/10 px-2.5 py-0.5 text-xs font-medium text-amber-600 dark:text-amber-400">
              Connect email
            </span>
          ) : stats && stats.review_count > 0 ? (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-orange-500/10 px-2.5 py-0.5 text-xs font-medium text-orange-600 dark:text-orange-400">
              {stats.review_count} needs review
            </span>
          ) : null}
        </div>
      }
    />
  );
}
