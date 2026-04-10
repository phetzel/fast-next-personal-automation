"""Database models."""

# ruff: noqa: I001, RUF022 - Imports structured for Jinja2 template conditionals
from app.db.models.user import User
from app.db.models.session import Session
from app.db.models.conversation import Conversation, Message, ToolCall
from app.db.models.webhook import Webhook, WebhookDelivery
from app.db.models.pipeline_run import PipelineRun, PipelineRunStatus, PipelineTriggerType
from app.db.models.job import Job, JobStatus
from app.db.models.job_profile import JobProfile
from app.db.models.resume import Resume
from app.db.models.story import Story
from app.db.models.project import Project
from app.db.models.email_source import EmailSource
from app.db.models.email_message import EmailMessage
from app.db.models.email_action_log import EmailActionLog
from app.db.models.email_sync import EmailSync
from app.db.models.email_destination import EmailDestination
from app.db.models.email_message_destination import EmailMessageDestination
from app.db.models.scheduled_task import ScheduledTask, ScheduleKind
from app.db.models.agent_task import AgentTask, AgentTaskStatus
from app.db.models.integration_token import (
    IntegrationProvider,
    IntegrationToken,
    IntegrationScope,
)
from app.db.models.finance import (
    FinancialAccount,
    Transaction,
    Budget,
    RecurringExpense,
    FinanceCategory,
    AccountType,
    TransactionType,
    TransactionSource,
    BillingCycle,
)

__all__ = [
    "User",
    "Session",
    "Conversation",
    "Message",
    "ToolCall",
    "Webhook",
    "WebhookDelivery",
    "PipelineRun",
    "PipelineRunStatus",
    "PipelineTriggerType",
    "Job",
    "JobStatus",
    "JobProfile",
    "Resume",
    "Story",
    "Project",
    "EmailSource",
    "EmailMessage",
    "EmailActionLog",
    "EmailSync",
    "EmailDestination",
    "EmailMessageDestination",
    "ScheduledTask",
    "ScheduleKind",
    "AgentTask",
    "AgentTaskStatus",
    "IntegrationToken",
    "IntegrationProvider",
    "IntegrationScope",
    "FinancialAccount",
    "Transaction",
    "Budget",
    "RecurringExpense",
    "FinanceCategory",
    "AccountType",
    "TransactionType",
    "TransactionSource",
    "BillingCycle",
]
