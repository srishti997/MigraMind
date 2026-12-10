# Isolated ingress diagnostic

This standalone, standard-library service is not MigraMind. It has no database, application imports, authentication endpoints, health records or demo password. It has not been deployed. Every GET returns the same fixed body; HEAD returns no body; responses are non-cacheable. Requests are not logged by the application unless they contain the separate, random diagnostic token and one of three fixed probe labels. Even authorized logs contain only bounded classifications and a per-process keyed peer digest, never header values, raw IPs, environment or token. At most 24 events are logged per process. This token gates observation logging; it is not a network firewall, and provider infrastructure may retain its own request metadata.

## Important restriction

Render Free web services are publicly reachable; Render's web-service inbound IP restrictions require Scale or Enterprise. This tool alone cannot enforce the previously required restricted network access. Do not deploy until the owner approves an independently effective restriction or explicitly approves the residual public exposure of the fixed response and bounded token-gated diagnostic logs. Limit service lifetime, protect dashboard logs, and use a new random diagnostic token that is unrelated to any account or demo password. Never use an actual MigraMind deployment or user data.

## Render dashboard (only after separate approval)

- Service: Web Service; name `migramind-ingress-diagnostic` (adjust only if already taken); Free; Python runtime.
- Repository/branch: owner-controlled repository and reviewed diagnostic branch; root directory `prototypes/ingress_diagnostic`.
- Python version: `PYTHON_VERSION=3.13.11`.
- Build command: `python -c "print('No dependencies')"`.
- Start command: `python server.py`.
- HTTP health check path: `/health`. It is the same fixed non-sensitive response as every GET. Check status and Render dashboard health separately; unauthenticated health probes do not create observation records.
- Environment: Render-provided `PORT`; set `DIAG_PROBE_TOKEN` as a new randomly generated URL-safe secret of 32 to 256 characters (letters, digits, `_` and `-`); `DIAG_EXPECTED_HOST` to the exact assigned Render diagnostic hostname (no scheme or port); `DIAG_EXPECTED_ORIGIN` to the exact HTTPS origin of the separate diagnostic Vercel project (no path or trailing slash). The service refuses absent or malformed configuration and never prints those values.
- No disk, database, additional dependencies or MigraMind credentials.

## Isolated Vercel project

Create a separate diagnostic Vercel project, never the MigraMind project. Set root to `prototypes/ingress_diagnostic`, framework `Other`, install/build commands disabled, output directory `public`. After independently confirming the assigned diagnostic Render hostname and approving the change, copy `vercel.example.json` to `vercel.json` **only in the separate diagnostic deployment source**, replacing the placeholder with that exact hostname. Its `/diagnostic/:path*` destination retains `/diagnostic/`. The template is not active. Verify Vercel logs/configuration do not capture the diagnostic token. Do not enable caching. No repository commit or deployment is authorized by this document.

## Controlled PowerShell probes

First independently verify in the provider dashboards that both HTTPS hostnames below belong to the diagnostic services you own. Substitute the assigned hostnames; do not use the application backend or anyone else's service. Enter the new diagnostic token privately. These commands do not print headers, tokens, bodies or peer addresses. `Host` spoof probes may be rejected by provider routing before reaching the service; that absence is an observation, not proof of safe forwarding.

```powershell
$renderHost = 'YOUR-VERIFIED-DIAGNOSTIC.onrender.com'
$vercelHost = 'YOUR-VERIFIED-DIAGNOSTIC.vercel.app'
$origin = "https://$vercelHost"
$diagToken = [System.Net.NetworkCredential]::new('', (Read-Host 'Diagnostic token' -AsSecureString)).Password
if ($diagToken.Length -lt 32 -or $renderHost -notmatch '\.onrender\.com$' -or $vercelHost -notmatch '\.vercel\.app$') { throw 'Verify owned diagnostic hosts and token' }
Add-Type -AssemblyName System.Net.Http
function Invoke-DiagnosticProbe([string]$uri, [string]$label, [bool]$spoof, [bool]$spoofHost) {
  $handler = [System.Net.Http.HttpClientHandler]::new()
  $handler.AllowAutoRedirect = $false
  $client = [System.Net.Http.HttpClient]::new($handler)
  $request = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Get, $uri)
  try {
    [void]$request.Headers.TryAddWithoutValidation('X-Diag-Token', $diagToken)
    [void]$request.Headers.TryAddWithoutValidation('X-Diag-Probe', $label)
    [void]$request.Headers.TryAddWithoutValidation('Origin', $(if ($spoof) {'https://spoof.invalid'} else {$origin}))
    if ($spoof) {
      [void]$request.Headers.TryAddWithoutValidation('X-Forwarded-Proto', 'http')
      [void]$request.Headers.TryAddWithoutValidation('X-Forwarded-For', '203.0.113.42')
      [void]$request.Headers.TryAddWithoutValidation('X-Forwarded-Host', 'spoof.invalid')
      [void]$request.Headers.TryAddWithoutValidation('Forwarded', 'for=203.0.113.42;proto=http;host=spoof.invalid')
    }
    if ($spoofHost) { $request.Headers.Host = 'spoof.invalid' }
    $response = $client.SendAsync($request).GetAwaiter().GetResult()
    try { [pscustomobject]@{ Probe=$label; Status=[int]$response.StatusCode } } finally { $response.Dispose() }
  } finally { $request.Dispose(); $client.Dispose(); $handler.Dispose() }
}
Invoke-DiagnosticProbe "https://$renderHost/health" control $false $false
Invoke-DiagnosticProbe "https://$renderHost/diagnostic/probe" control $false $false
Invoke-DiagnosticProbe "https://$renderHost/diagnostic/probe" spoof $true $false
Invoke-DiagnosticProbe "https://$renderHost/diagnostic/probe" spoof $true $true
Invoke-DiagnosticProbe "https://$vercelHost/diagnostic/probe" rewrite $false $false
Invoke-DiagnosticProbe "https://$vercelHost/diagnostic/probe" spoof $true $false
Invoke-DiagnosticProbe "https://$vercelHost/diagnostic/probe" spoof $true $true
Remove-Variable diagToken
```

Review only the token-gated structured records in private Render logs. `peer_digest` is stable only within one process and cannot establish ownership or a stable trusted IP range. `transport_scheme=http` is the diagnostic server's internal plain HTTP socket; it does not prove the original client scheme. `forwarded_proto`, `forwarded_host`, `forwarded_for`, `forwarded`, `host` and `origin` report only fixed categories; `spoof_marker` means the corresponding test input reached this service. Vercel, Render or .NET may normalize or drop headers before arrival. Raw headers and raw peer addresses are not emitted. Health status comes from the Render dashboard and the control response, not from unauthenticated log samples. A service restart rotates the digest key and resets the 24-event cap.

## Acceptance, refusal and removal

Fixed responses must contain no request values; cache control must remain `no-store`; unauthorized requests must produce no observation log; a missing token/config must prevent startup. A spoofed value reaching a header does not alone prove whether a real application should trust it. Refuse application deployment if immediate proxy identity, trusted forwarding semantics, HTTPS scheme, client-IP chain, exact Host/Origin, health behavior, cache policy, or cookie/CSRF behavior remain ambiguous. Measurements do not establish a stable CIDR, protection against privileged actors, or provider guarantees: obtain authoritative provider documentation or written confirmation and independently review the evidence.

After separately approved testing, remove or disable the diagnostic Vercel deployment/rewrite and Render service using their dashboards; independently verify both URLs no longer serve the diagnostic. Rotate/discard the diagnostic token, restrict or remove logs according to the provider's actual retention controls, and retain only redacted findings. No automatic teardown exists here.

Render Free has a 15-minute idle spin-down, cold starts and finite monthly free hours; outbound bandwidth and build minutes can have usage limits or charges. Vercel Hobby has usage limits. Check current dashboards and provider terms before approval; zero cost is not guaranteed.

## Alternatives for separate approval

1. Host frontend and backend together on Render: removes the Vercel-to-Render hop but still requires verified Render HTTPS/proxy trust, disposable SQLite startup and abuse controls.
2. Use a provider-documented authenticated ingress or trusted proxy mechanism: acceptable only if its exact peer identity, header sanitization and cost fit are independently verified; no such mechanism is assumed here.
3. Publish a static synthetic-only Vercel portfolio without a backend: avoids live authentication, cookies, databases and proxy trust, but cannot demonstrate real API persistence or sessions.
