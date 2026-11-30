-- The backend connects directly to PostgreSQL. Browser and Data API clients
-- must not access application tables; authorization is enforced by the backend.
-- The backend must use the table owner (or a role with BYPASSRLS).

alter table public.users enable row level security;
alter table public.workbooks enable row level security;
alter table public.workbook_members enable row level security;
alter table public.quizzes enable row level security;
alter table public.questions enable row level security;
alter table public.quiz_attempts enable row level security;
alter table public.responses enable row level security;
alter table public.ranking_configs enable row level security;
alter table public.audit_logs enable row level security;
alter table public.bible_verses enable row level security;

revoke all privileges on table
  public.users,
  public.workbooks,
  public.workbook_members,
  public.quizzes,
  public.questions,
  public.quiz_attempts,
  public.responses,
  public.ranking_configs,
  public.audit_logs,
  public.bible_verses
from anon, authenticated;
