// Vercel Node function. Browser requests never select a destination or send the relay key.
const session = '__Host-migramind_sandbox'
const recovery = '__Host-migramind_recovery'
const routes = new Map([
  ['session', ['POST', 'session']], ['resume', ['GET', 'records']],
  ['read', ['GET', 'records']], ['add', ['POST', 'records']],
  ['edit', ['PUT', 'records']], ['remove', ['DELETE', 'records']],
  ['reset', ['POST', 'reset']], ['revoke', ['POST', 'revoke']],
])
const token = /^[a-zA-Z0-9_-]{43}$/
const reply = (status, data = {}) => Response.json(data, {
  status, headers: {'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff'},
})

function cookie(headers, name) {
  const entries = (headers.get('cookie') || '').split(';').map(x => x.trim())
    .filter(x => x.startsWith(name + '='))
  const value = entries[0]?.slice(name.length + 1)
  return entries.length === 1 && token.test(value) ? value : ''
}

async function payload(request) {
  if (!request.body || Number(request.headers.get('content-length')) > 256) return null
  const reader = request.body.getReader()
  const bytes = new Uint8Array(256)
  let size = 0
  while (true) {
    const {done, value} = await reader.read()
    if (done) return bytes.slice(0, size)
    if (size + value.length > bytes.length) {
      await reader.cancel()
      return null
    }
    bytes.set(value, size)
    size += value.length
  }
}

export default {
  async fetch(request) {
    const {DEMO_ORIGIN: origin, DEMO_PROXY_KEY: key, DEMO_RENDER_ORIGIN: target} = process.env
    if (!/^https:\/\/[a-z0-9-]+\.vercel\.app$/.test(origin) ||
        !/^https:\/\/[a-z0-9-]+\.onrender\.com$/.test(target) ||
        !/^[a-f0-9]{64}$/.test(key)) return reply(503)
    const url = new URL(request.url)
    const h = request.headers
    if (request.method !== 'POST' || url.origin !== origin ||
        h.get('host') !== url.host || h.get('origin') !== origin ||
        h.get('sec-fetch-site') !== 'same-origin' || h.get('x-demo-request') !== '1' ||
        h.get('content-type') !== 'application/json') return reply(403)
    const op = url.searchParams.get('op')
    if (!routes.has(op) || url.searchParams.size !== 1) return reply(400)
    const [method, path] = routes.get(op)
    const raw = cookie(h, session)
    const csrf = op === 'resume' ? cookie(h, recovery) : h.get('x-sandbox-csrf')
    if (op !== 'session' && (!raw || !token.test(csrf))) return reply(401)

    try {
      const bytes = await payload(request)
      if (!bytes) return reply(413)
      const headers = {'Content-Type': 'application/json', Origin: origin, 'X-Demo-Key': key}
      if (raw) headers.Cookie = session + '=' + raw
      if (op !== 'session') headers['X-Sandbox-CSRF'] = csrf
      const upstream = await fetch(target + '/sandbox/' + path, {
        method, headers, body: method === 'GET' ? undefined : bytes,
        redirect: 'error', signal: AbortSignal.timeout(75000),
      })
      if (!upstream.ok) return reply([401,404,409,413,422,429].includes(upstream.status) ? upstream.status : 503)
      if (upstream.status !== 200 || !upstream.headers.get('content-type')?.startsWith('application/json')) return reply(503)
      const data = await upstream.json()
      if (op === 'resume') data.csrf_token = csrf
      const response = reply(200, data)
      if (op === 'session' || op === 'revoke') {
        const value = upstream.headers.get('set-cookie')
        if (!value?.startsWith(session + '=') || !/; Secure/i.test(value) ||
            !/; HttpOnly/i.test(value) || !/; SameSite=strict/i.test(value) ||
            !/; Path=\/(;|$)/i.test(value) || /; Domain=/i.test(value)) return reply(503)
        const start = op === 'session'
        if (start && (!token.test(data.csrf_token) || !token.test(value.split(';')[0].slice(session.length + 1)))) return reply(503)
        response.headers.append('Set-Cookie', value)
        // Recovery is only exposed after an exact-origin POST and a successful authenticated read.
        response.headers.append('Set-Cookie', recovery + '=' + (start ? data.csrf_token : '') +
          '; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=' + (start ? 3600 : 0))
      }
      return response
    } catch {
      return reply(503)
    }
  },
}
