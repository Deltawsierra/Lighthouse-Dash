import { NextRequest, NextResponse } from 'next/server';

/**
 * Same-origin proxy to the FastAPI backend.
 *
 *   /api/proxy/api/v1/lkp-tables  ->  ${FASTAPI_INTERNAL_URL}/api/v1/lkp-tables
 *
 * The browser never talks to FastAPI directly, which avoids CORS (the backend
 * has no CORS middleware yet) and keeps the backend host off the client.
 */

const BACKEND_URL = process.env.FASTAPI_INTERNAL_URL || 'http://localhost:8080';

// Statuses whose responses must not carry a body. Passing even '' as the body
// for these makes the Response constructor throw, which previously surfaced
// every successful DELETE (204) as a 502 "Backend unavailable".
const NULL_BODY_STATUSES = new Set([101, 204, 205, 304]);

// Request headers worth forwarding upstream.
const FORWARD_REQUEST_HEADERS = ['authorization', 'x-forwarded-access-token', 'content-type'];

// Response headers the client actually reads. `no-change` is how PUT tells the
// UI that nothing was different and no new history version was written.
const FORWARD_RESPONSE_HEADERS = ['content-type', 'no-change', 'www-authenticate'];

async function proxyRequest(request: NextRequest) {
  const path = request.nextUrl.pathname.replace(/^\/api\/proxy/, '');
  const targetUrl = `${BACKEND_URL}${path}${request.nextUrl.search}`;

  const headers: Record<string, string> = {};
  for (const name of FORWARD_REQUEST_HEADERS) {
    const value = request.headers.get(name);
    if (value) headers[name] = value;
  }

  const init: RequestInit = { method: request.method, headers };
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    const body = await request.text();
    if (body) init.body = body;
  }

  let upstream: Response;
  try {
    upstream = await fetch(targetUrl, init);
  } catch {
    // Only network failures land here now — the backend is down or unreachable.
    return NextResponse.json({ detail: 'Backend unavailable' }, { status: 502 });
  }

  const responseHeaders = new Headers();
  for (const name of FORWARD_RESPONSE_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }

  if (NULL_BODY_STATUSES.has(upstream.status)) {
    return new NextResponse(null, { status: upstream.status, headers: responseHeaders });
  }

  return new NextResponse(await upstream.text(), {
    status: upstream.status,
    headers: responseHeaders,
  });
}

export const GET = proxyRequest;
export const POST = proxyRequest;
export const PUT = proxyRequest;
export const PATCH = proxyRequest; // /api/v1/mappings/{key}/map uses PATCH
export const DELETE = proxyRequest;
