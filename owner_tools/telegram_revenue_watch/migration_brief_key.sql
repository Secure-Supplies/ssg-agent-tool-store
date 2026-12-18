-- Applied after migration.sql. Key check for the read-only brief endpoint (edge function tg-brief).
create or replace function public.tg_brief_for_key(candidate text)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare want text;
begin
  select value into want from tg_config where name = 'brief_key_sha256';
  if want is null or length(want) <> 64 or candidate is null or length(candidate) < 32 then return null; end if;
  if encode(sha256(convert_to(candidate, 'UTF8')), 'hex') <> lower(want) then return null; end if;
  return public.tg_revenue_brief();
end;
$$;
revoke all on function public.tg_brief_for_key(text) from public, anon, authenticated;
grant execute on function public.tg_brief_for_key(text) to service_role;
