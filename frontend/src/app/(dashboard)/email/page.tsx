"use client";

import {
  EmailOverviewHeader,
  LatestInboxRunPanel,
  EmailOverviewQuickActionsGrid,
  EmailOverviewStatsPanel,
  useEmailOverviewScreen,
} from "@/components/screens/dashboard/email/overview";

export default function EmailOverviewPage() {
  const screen = useEmailOverviewScreen();

  return (
    <div className="space-y-6">
      <EmailOverviewHeader
        isProcessing={screen.isProcessing}
        hasSources={screen.sources.length > 0}
        onProcessInbox={screen.handleProcessInbox}
      />
      <EmailOverviewQuickActionsGrid />
      <EmailOverviewStatsPanel
        stats={screen.stats}
        sourcesCount={screen.sources.length}
        isLoading={screen.isLoading}
      />
      <LatestInboxRunPanel
        stats={screen.stats}
        isLoading={screen.isLoading}
        sourcesCount={screen.sources.length}
      />
    </div>
  );
}
