from app.models.ai_ext import AIFeedbackRating, AIMentorMessage, LearningPath, PromptTemplate
from app.models.ai_log import AIInteractionLog
from app.models.ai_v21 import AIEvaluationCase, AIGeneratedDraft, AIModelConfig
from app.models.aptitude import AptitudePracticeSession
from app.models.arena_telemetry_pr21 import ArenaMatchEvent
from app.models.assessment_v34 import AIUsageQuota, AssessmentScheduleWindow, DesignRubricTemplate
from app.models.audit import AuditLog
from app.models.auth_ext import (
    EmailVerificationToken,
    LoginHistory,
    PasswordResetToken,
    UserAPIKey,
    UserMFA,
    UserSession,
)
from app.models.billing import Invoice, Subscription, SubscriptionStatus, SubscriptionTier
from app.models.billing_v14 import PaidEvent, PaidEventTicket
from app.models.certificate import Certificate
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeParticipation,
    ChallengeStatus,
    ParticipationStatus,
    Submission,
    SubmissionStatus,
)
from app.models.challenge_ext import (
    ChallengeBookmark,
    ChallengeComment,
    ExecutionJobStatus,
    SubmissionExecutionJob,
)
from app.models.challenge_v3 import (
    ChallengePrerequisite,
    ChallengeTemplate,
    ChallengeVersion,
)
from app.models.design_review import DesignReview
from app.models.design_v2 import (
    DesignEvaluatorAssignment,
    DesignRevisionRequest,
    DesignSubmissionAsset,
)
from app.models.gamification import Badge, UserBadge, XPTransaction
from app.models.idempotency import BackgroundJob, IdempotencyRecord, RevokedToken
from app.models.matchmaking import MatchmakingStatus, MatchmakingTicket, PlayerRating
from app.models.mentorship import MentorProfile, MentorshipSession, MentorshipStatus
from app.models.mentorship_goals_pr25 import MentorshipGoal
from app.models.messaging import DirectMessage, ScheduledReminder
from app.models.notification import Notification, NotificationCategory, NotificationPreference
from app.models.org_ext import CohortMember, OrganizationAnnouncement, OrganizationCohort
from app.models.org_v11 import OrganizationDepartment, OrganizationInvitation
from app.models.org_v24 import AssessmentCampaign, OrganizationAuditLog, OrganizationTenantConfig
from app.models.organization import Organization, OrganizationMember, OrgMemberRole
from app.models.platform import FeatureFlag
from app.models.portfolio_v13 import PortfolioProfile
from app.models.promo import PromoCode
from app.models.question_bank import QuestionBankItem
from app.models.quests_v37 import QuestDefinition, UserQuestProgress
from app.models.quiz_session_pr14 import QuizSession
from app.models.rewards import DailyCheckIn, ReferralInvite
from app.models.rewards_v2 import RewardCatalogItem, RewardRedemption, RewardRule
from app.models.season import Season, SeasonStanding
from app.models.snippet import CodeSnippet
from app.models.solution import SharedSolution
from app.models.solution_votes_pr32 import SolutionVote
from app.models.study_room import StudyRoom, StudyRoomNote, StudyRoomParticipant
from app.models.study_room_tasks_pr26 import StudyRoomTask, StudyRoomTimer
from app.models.team_ext import TeamMessage
from app.models.team_v10 import TeamJoinRequest
from app.models.tournament import (
    MatchStatus,
    Team,
    TeamMember,
    Tournament,
    TournamentEntry,
    TournamentFormat,
    TournamentMatch,
    TournamentStatus,
)
from app.models.tournament_v23 import MatchDispute, MatchSchedule, TournamentDivision
from app.models.user import User, UserRole
from app.models.webhook import WebhookDelivery, WebhookEndpoint

__all__ = [
    "User",
    "UserRole",
    "Challenge",
    "ChallengeCategory",
    "ChallengeDifficulty",
    "ChallengeStatus",
    "ChallengeParticipation",
    "ParticipationStatus",
    "Submission",
    "SubmissionStatus",
    "DesignReview",
    "DesignSubmissionAsset",
    "DesignEvaluatorAssignment",
    "DesignRevisionRequest",
    "XPTransaction",
    "Badge",
    "UserBadge",
    "Team",
    "TeamMember",
    "Tournament",
    "TournamentEntry",
    "TournamentMatch",
    "TournamentFormat",
    "TournamentStatus",
    "MatchStatus",
    "AIInteractionLog",
    "AptitudePracticeSession",
    "Organization",
    "OrganizationMember",
    "OrgMemberRole",
    "Subscription",
    "SubscriptionTier",
    "SubscriptionStatus",
    "Invoice",
    "PaidEvent",
    "PaidEventTicket",
    "AuditLog",
    "Notification",
    "NotificationCategory",
    "NotificationPreference",
    "UserSession",
    "UserAPIKey",
    "EmailVerificationToken",
    "PasswordResetToken",
    "UserMFA",
    "LoginHistory",
    "ChallengeBookmark",
    "ChallengeComment",
    "ChallengeTemplate",
    "ChallengeVersion",
    "ChallengePrerequisite",
    "SubmissionExecutionJob",
    "ExecutionJobStatus",
    "PromptTemplate",
    "AIMentorMessage",
    "LearningPath",
    "AIFeedbackRating",
    "TeamMessage",
    "TeamJoinRequest",
    "Certificate",
    "FeatureFlag",
    "PortfolioProfile",
    "WebhookEndpoint",
    "WebhookDelivery",
    "OrganizationCohort",
    "CohortMember",
    "OrganizationAnnouncement",
    "OrganizationDepartment",
    "OrganizationInvitation",
    "PromoCode",
    "PlayerRating",
    "MatchmakingTicket",
    "MatchmakingStatus",
    "QuestionBankItem",
    "Season",
    "SeasonStanding",
    "SharedSolution",
    "StudyRoom",
    "StudyRoomParticipant",
    "StudyRoomNote",
    "MentorProfile",
    "MentorshipSession",
    "MentorshipStatus",
    "DirectMessage",
    "ScheduledReminder",
    "CodeSnippet",
    "DailyCheckIn",
    "ReferralInvite",
    "RewardCatalogItem",
    "RewardRedemption",
    "RewardRule",
    "AIGeneratedDraft",
    "AIModelConfig",
    "AIEvaluationCase",
    "TournamentDivision",
    "MatchSchedule",
    "MatchDispute",
    "AssessmentCampaign",
    "OrganizationTenantConfig",
    "OrganizationAuditLog",
    "IdempotencyRecord",
    "BackgroundJob",
    "RevokedToken",
    "QuestDefinition",
    "UserQuestProgress",
    "DesignRubricTemplate",
    "AssessmentScheduleWindow",
    "AIUsageQuota",
    "QuizSession",
    "ArenaMatchEvent",
    "MentorshipGoal",
    "StudyRoomTask",
    "StudyRoomTimer",
    "SolutionVote",
]
