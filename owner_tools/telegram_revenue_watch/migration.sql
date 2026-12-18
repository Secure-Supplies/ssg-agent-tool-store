-- Read-only revenue brief for the Secure Supplies Telegram bot (Supabase project of the bot).
create or replace function public.tg_revenue_brief()
returns jsonb language sql stable security invoker set search_path = public as $$
  select jsonb_build_object(
    'generated_at', now(),
    'products_active', (select count(*) from tg_products where active),
    'products_deliverable', (select count(*) from tg_products where active and file_id is not null),
    'products_missing_file', (select coalesce(jsonb_agg(id order by id), '[]'::jsonb) from tg_products where active and file_id is null),
    'orders_30d', (select count(*) from tg_orders where created > now() - interval '30 days' and refunded_at is null),
    'stars_30d', (select coalesce(sum(stars), 0) from tg_orders where created > now() - interval '30 days' and refunded_at is null),
    'refunds_30d', (select count(*) from tg_orders where created > now() - interval '30 days' and refunded_at is not null),
    'orders_by_product_30d', (select coalesce(jsonb_object_agg(product_id, n), '{}'::jsonb) from (select product_id, count(*) n from tg_orders where created > now() - interval '30 days' and refunded_at is null group by 1) s),
    'posts_queued', (select count(*) from tg_posts where sent_at is null and approved),
    'last_post_at', (select max(sent_at) from tg_posts),
    'members_latest', (select coalesce(jsonb_object_agg(chat, members), '{}'::jsonb) from (select distinct on (chat) chat, members from tg_metrics order by chat, day desc) m)
  );
$$;
revoke all on function public.tg_revenue_brief() from public, anon, authenticated;
grant execute on function public.tg_revenue_brief() to service_role;
