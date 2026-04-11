import { PageHeader } from "@/components/shared/layout";
import { Button } from "@/components/ui";
import Link from "next/link";
import { ROUTES } from "@/lib/constants";
import { Loader2, Sparkles } from "lucide-react";

interface EmailOverviewHeaderProps {
  isProcessing: boolean;
  hasSources: boolean;
  onProcessInbox: () => void;
}

export function EmailOverviewHeader({
  isProcessing,
  hasSources,
  onProcessInbox,
}: EmailOverviewHeaderProps) {
  return (
    <PageHeader
      title="Email Overview"
      description="Process your inbox, route job and finance emails, and review follow-up queues."
      actions={
        <>
          <Button variant="outline" asChild>
            <Link href={ROUTES.EMAIL_TRIAGE}>
              <Sparkles className="mr-2 h-4 w-4" />
              Open Triage
            </Link>
          </Button>
          <Button onClick={onProcessInbox} disabled={isProcessing || !hasSources}>
            {isProcessing ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <Sparkles className="mr-2 h-4 w-4" />
                Process Inbox
              </>
            )}
          </Button>
        </>
      }
    />
  );
}
