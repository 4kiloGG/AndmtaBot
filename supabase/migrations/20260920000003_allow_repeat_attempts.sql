-- Allow users to retry quizzes while marking only the first attempt for scoring.

alter table public.quizzes
  drop constraint if exists quizzes_max_attempts_check;

alter table public.quizzes
  alter column max_attempts drop not null,
  alter column max_attempts drop default;

update public.quizzes
set max_attempts = null;

alter table public.quiz_attempts
  add column if not exists counts_for_score boolean not null default true;
