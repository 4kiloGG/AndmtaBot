-- Give every quiz a visible 45-second default time limit.

update public.quizzes
set time_limit_seconds = 45
where time_limit_seconds is null;

alter table public.quizzes
  alter column time_limit_seconds set default 45;
