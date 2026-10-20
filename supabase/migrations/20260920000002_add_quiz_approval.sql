-- Add an approval stage so authors cannot publish directly.

alter table public.quizzes
  drop constraint if exists quizzes_status_check;

alter table public.quizzes
  add constraint quizzes_status_check
  check (status in ('draft', 'pending_approval', 'published', 'archived'));
