// Read-only revenue brief. Authenticates with its own key (x-brief-key), never the service key.
// The key's SHA-256 hash lives in tg_config (name = 'brief_key_sha256'); until it is set, every call is refused.
const env = (k: string) => Deno.env.get(k) ?? '';

Deno.serve(async (req: Request) => {
  const deny = () => new Response('forbidden', { status: 403 });
  if (req.method !== 'POST' && req.method !== 'GET') return deny();
  const key = req.headers.get('x-brief-key') ?? '';
  if (key.length < 32 || key.length > 200) return deny();
  try {
    const res = await fetch(`${env('SUPABASE_URL')}/rest/v1/rpc/tg_brief_for_key`, {
      method: 'POST',
      headers: {
        apikey: env('SUPABASE_SERVICE_ROLE_KEY'),
        authorization: `Bearer ${env('SUPABASE_SERVICE_ROLE_KEY')}`,
        'content-type': 'application/json',
      },
      body: JSON.stringify({ candidate: key }),
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) return new Response('unavailable', { status: 502 });
    const brief = await res.json();
    if (!brief || typeof brief !== 'object') return deny();
    return Response.json(brief, { headers: { 'cache-control': 'no-store' } });
  } catch {
    return new Response('unavailable', { status: 502 });
  }
});
