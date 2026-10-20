-- Add the contributor role from the documented workbook permission hierarchy.

alter table public.workbook_members
  drop constraint if exists workbook_members_role_check;

alter table public.workbook_members
  add constraint workbook_members_role_check
  check (role in ('owner', 'admin', 'editor', 'contributor', 'viewer', 'participant'));
