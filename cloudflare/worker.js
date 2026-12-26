const json = (data, status = 200, extra = {}) => new Response(JSON.stringify(data), {
  status,
  headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra },
});
const encoder = new TextEncoder();
const WINDOW_MS = 2 * 60 * 60 * 1000;
const LANGS = new Set(["asm","ben","brx","doi","kas-arab","kas-deva","pan","san","mai","mal","sat","snd-arab","snd-deva","mar","mni-beng","tam","mni-mtei","tel","gom","guj","hin","npi","urd","kan","ory"]);
const cors = (request, methods = "GET, POST, OPTIONS") => ({
  "access-control-allow-origin": "*",
  "access-control-allow-methods": methods,
  "access-control-allow-headers": "content-type, authorization",
  "vary": "Origin",
});
function authorized(request, env) {
  const expected = env.TRANSLATION_INGEST_TOKEN;
  return !!expected && request.headers.get("authorization") === "Bearer " + expected;
}
async function firebaseAdminAuthorized(request, env) {
  if (authorized(request, env)) return true;
  const header = request.headers.get('authorization') || '';
  const token = header.replace(/^Bearer\s+/i, '');
  if (!token || !env.FIREBASE_WEB_API_KEY) return false;
  const response = await fetch('https://identitytoolkit.googleapis.com/v1/accounts:lookup?key=' + encodeURIComponent(env.FIREBASE_WEB_API_KEY), {
    method: 'POST',
    headers: { 'content-type': 'application/json', referer: 'https://newstally.in/' },
    body: JSON.stringify({ idToken: token }),
  });
  if (!response.ok) return false;
  const result = await response.json();
  const user = result.users && result.users[0];
  return !!user && String(user.email || '').toLowerCase() === 'newstallyofficial@gmail.com' && user.emailVerified === true;
}
function safeId(value) {
  return typeof value === "string" && /^[A-Za-z0-9_-]{1,160}$/.test(value);
}
function withinWindow(publishedAt) {
  const now = Date.now();
  return Number.isFinite(publishedAt) && publishedAt <= now + 5 * 60 * 1000 && publishedAt >= now - WINDOW_MS;
}
async function b2Authorize(env) {
  const credentials = btoa(env.B2_KEY_ID + ":" + env.B2_APPLICATION_KEY);
  const response = await fetch("https://api.backblazeb2.com/b2api/v3/b2_authorize_account", {
    headers: { authorization: "Basic " + credentials },
  });
  if (!response.ok) throw new Error("b2_authorize_failed");
  return response.json();
}
async function b2Upload(env, key, value) {
  const auth = await b2Authorize(env);
  const storage = auth.apiInfo.storageApi;
  const uploadResponse = await fetch(storage.apiUrl + "/b2api/v3/b2_get_upload_url", {
    method: "POST",
    headers: { authorization: auth.authorizationToken, "content-type": "application/json" },
    body: JSON.stringify({ bucketId: env.B2_BUCKET_ID }),
  });
  if (!uploadResponse.ok) throw new Error("b2_upload_url_failed");
  const upload = await uploadResponse.json();
  const bytes = encoder.encode(typeof value === "string" ? value : JSON.stringify(value));
  const digest = await crypto.subtle.digest("SHA-1", bytes);
  const sha1 = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
  const file = await fetch(upload.uploadUrl, {
    method: "POST",
    headers: {
      authorization: upload.authorizationToken,
      "X-Bz-File-Name": encodeURIComponent(key),
      "Content-Type": "application/json",
      "X-Bz-Content-Sha1": sha1,
    },
    body: bytes,
  });
  if (!file.ok) throw new Error("b2_upload_failed");
  return file.json();
}
async function b2Download(env, key) {
  const auth = await b2Authorize(env);
  const url = auth.apiInfo.storageApi.downloadUrl + "/file/" +
    encodeURIComponent(env.B2_BUCKET_NAME) + "/" + encodeURIComponent(key);
  const response = await fetch(url, { headers: { authorization: auth.authorizationToken } });
  if (!response.ok) throw new Error("b2_download_failed");
  return response.json();
}
function objectKey(env, suffix) {
  return (env.B2_PREFIX || "translations/").replace(/^\/+|\/+$/g, "") + "/" + suffix;
}
async function handleIngest(request, env) {
  if (!await firebaseAdminAuthorized(request, env)) return json({ error: "unauthorized" }, 401);
  const body = await request.json().catch(() => null);
  if (!body || !safeId(body.article_id)) return json({ error: "invalid_article_id" }, 400);
  const title = String(body.title || "").trim().slice(0, 300);
  const content = String(body.body || body.content || "").trim();
  const summary = String(body.summary || "").trim().slice(0, 2000);
  const publishedAt = Number(body.published_at_ms);
  const sourceLang = String(body.source_language || "eng");
  if (!title || !content || content.length > 60000) return json({ error: "invalid_article_content" }, 400);
  if (!withinWindow(publishedAt)) return json({ error: "article_outside_two_hour_window" }, 422);
  const targets = [...new Set((Array.isArray(body.target_languages) ? body.target_languages : String(env.DEFAULT_TARGET_LANGUAGES || "hin").split(","))
    .map(x => String(x).trim()).filter(x => LANGS.has(x)))].slice(0, 22);
  if (!targets.length) return json({ error: "no_supported_target_languages" }, 400);
  const sourceKey = objectKey(env, "incoming/" + body.article_id + "/" + publishedAt + ".json");
  const source = { article_id: body.article_id, title, summary, body: content, source_language: sourceLang, published_at_ms: publishedAt };
  await b2Upload(env, sourceKey, source);
  const now = Date.now();
  const statements = targets.map(lang => env.DB.prepare(
    "INSERT INTO translation_jobs (job_id, article_id, target_lang, source_lang, source_object_key, source_published_at_ms, status, attempts, lease_until_ms, created_at_ms, updated_at_ms) VALUES (?, ?, ?, ?, ?, ?, 'pending', 0, 0, ?, ?) ON CONFLICT(article_id, target_lang) DO NOTHING"
  ).bind(body.article_id + ":" + lang, body.article_id, lang, sourceLang, sourceKey, publishedAt, now, now));
  await env.DB.batch(statements);
  return json({ accepted: true, article_id: body.article_id, queued_languages: targets, source_key: sourceKey }, 202, cors(request));
}
async function handleClaim(request, env) {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const now = Date.now();
  const cutoff = now - WINDOW_MS;
  const job = await env.DB.prepare(
    "SELECT job_id, article_id, target_lang, source_lang, source_object_key, source_published_at_ms, attempts FROM translation_jobs WHERE source_published_at_ms >= ? AND source_published_at_ms <= ? AND (status = 'pending' OR (status = 'processing' AND lease_until_ms < ?)) ORDER BY created_at_ms ASC LIMIT 1"
  ).bind(cutoff, now + 5 * 60 * 1000, now).first();
  if (!job) return json({ job: null });
  const leaseUntil = now + 60 * 60 * 1000;
  const update = await env.DB.prepare(
    "UPDATE translation_jobs SET status = 'processing', attempts = attempts + 1, lease_until_ms = ?, updated_at_ms = ? WHERE job_id = ? AND (status = 'pending' OR lease_until_ms < ?)"
  ).bind(leaseUntil, now, job.job_id, now).run();
  if (!update.meta?.changes) return json({ job: null });
  try {
    const source = await b2Download(env, job.source_object_key);
    return json({ job: { ...job, attempts: Number(job.attempts) + 1, source: { title: source.title, summary: source.summary, body: source.body } } });
  } catch (error) {
    await env.DB.prepare("UPDATE translation_jobs SET status = 'pending', lease_until_ms = 0, last_error = 'source_read_failed', updated_at_ms = ? WHERE job_id = ?")
      .bind(Date.now(), job.job_id).run();
    throw error;
  }
}
async function handleComplete(request, env) {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const body = await request.json().catch(() => null);
  if (!body || typeof body.job_id !== "string" || typeof body.translated_body !== "string" || !body.translated_body.trim()) {
    return json({ error: "invalid_translation_payload" }, 400);
  }
  if ([body.translated_title, body.translated_summary, body.translated_body].some(value => String(value || "").length > 120000)) return json({ error: "translation_too_large" }, 413);
  const job = await env.DB.prepare("SELECT * FROM translation_jobs WHERE job_id = ?").bind(body.job_id).first();
  if (!job || job.status !== "processing" || Number(job.lease_until_ms) < Date.now()) return json({ error: "job_not_eligible" }, 404);
  const translatedAt = Date.now();
  const key = objectKey(env, "articles/" + job.article_id + "/" + job.target_lang + ".json");
  const record = {
    article_id: job.article_id,
    source_language: job.source_lang,
    target_language: job.target_lang,
    translated_title: String(body.translated_title || ""),
    translated_summary: String(body.translated_summary || ""),
    translated_body: body.translated_body,
    model_id: String(body.model_id || "ai4bharat/indictrans2"),
    model_revision: String(body.model_revision || ""),
    translated_at_ms: translatedAt,
    source_published_at_ms: Number(job.source_published_at_ms),
  };
  await b2Upload(env, key, record);
  await env.DB.batch([
    env.DB.prepare("INSERT INTO article_translations (article_id, target_lang, source_lang, object_key, translated_at_ms, source_published_at_ms, status) VALUES (?, ?, ?, ?, ?, ?, 'ready') ON CONFLICT(article_id, target_lang) DO UPDATE SET source_lang=excluded.source_lang, object_key=excluded.object_key, translated_at_ms=excluded.translated_at_ms, source_published_at_ms=excluded.source_published_at_ms, status='ready'")
      .bind(job.article_id, job.target_lang, job.source_lang, key, translatedAt, job.source_published_at_ms),
    env.DB.prepare("UPDATE translation_jobs SET status = 'done', lease_until_ms = 0, last_error = NULL, updated_at_ms = ? WHERE job_id = ?")
      .bind(translatedAt, job.job_id),
  ]);
  return json({ saved: true, article_id: job.article_id, language: job.target_lang, object_key: key });
}
async function handleFail(request, env) {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const body = await request.json().catch(() => null);
  if (!body || typeof body.job_id !== "string") return json({ error: "invalid_job" }, 400);
  const now = Date.now();
  const job = await env.DB.prepare("SELECT attempts FROM translation_jobs WHERE job_id = ?").bind(body.job_id).first();
  if (!job) return json({ error: "job_not_found" }, 404);
  const status = Number(job.attempts) >= 3 ? "failed" : "pending";
  await env.DB.prepare("UPDATE translation_jobs SET status = ?, lease_until_ms = 0, last_error = ?, updated_at_ms = ? WHERE job_id = ?")
    .bind(status, String(body.error_code || "translation_failed").slice(0, 80), now, body.job_id).run();
  return json({ recorded: true, status });
}
function urlForArticle(requestUrl, articleId, lang) {
  const url = new URL(requestUrl);
  url.pathname = "/v1/articles/" + encodeURIComponent(articleId);
  url.search = "?lang=" + encodeURIComponent(lang);
  return url.toString();
}
async function handleRead(request, env, articleId) {
  const lang = new URL(request.url).searchParams.get("lang") || "hin";
  if (!safeId(articleId) || !LANGS.has(lang)) return json({ error: "not_found" }, 404, cors(request));
  const cacheKey = new Request(urlForArticle(request.url, articleId, lang), { method: "GET" });
  try {
    const cached = await caches.default.match(cacheKey);
    if (cached) return cached;
  } catch {}
  const row = await env.DB.prepare("SELECT object_key FROM article_translations WHERE article_id = ? AND target_lang = ? AND status = 'ready'")
    .bind(articleId, lang).first();
  if (!row) return json({ error: "translation_not_found" }, 404, { ...cors(request), "cache-control": "public, max-age=30" });
  try {
    const record = await b2Download(env, row.object_key);
    const response = json(record, 200, { ...cors(request), "cache-control": "public, max-age=300, s-maxage=300, stale-while-revalidate=600" });
    try { await caches.default.put(cacheKey, response.clone()); } catch {}
    return response;
  } catch {
    return json({ error: "translation_storage_unavailable" }, 503, cors(request));
  }
}
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(request) });
    if (url.pathname === "/health" && request.method === "GET") {
      const configured = !!(env.DB && env.B2_KEY_ID && env.B2_APPLICATION_KEY && env.TRANSLATION_INGEST_TOKEN && env.B2_BUCKET_ID && env.FIREBASE_WEB_API_KEY);
      if (!configured) return json({ service: "NewsTally Translation Gateway", status: "configuration_missing", ready: false, window_hours: 2 }, 503);
      try {
        const [auth, database] = await Promise.all([
          b2Authorize(env),
          env.DB.prepare("SELECT 1 AS ok").first(),
        ]);
        const allowedBucket = auth.allowed && auth.allowed.bucketId;
        if (allowedBucket && allowedBucket !== env.B2_BUCKET_ID) throw new Error("b2_bucket_scope_mismatch");
        const storage = auth.apiInfo.storageApi;
        const uploadProbe = await fetch(storage.apiUrl + "/b2api/v3/b2_get_upload_url", {
          method: "POST",
          headers: { authorization: auth.authorizationToken, "content-type": "application/json" },
          body: JSON.stringify({ bucketId: env.B2_BUCKET_ID }),
        });
        if (!uploadProbe.ok) throw new Error("b2_write_permission_missing");
        const readProbe = await fetch(storage.downloadUrl + "/file/" + encodeURIComponent(env.B2_BUCKET_NAME) + "/" + encodeURIComponent(objectKey(env, "_health-probe")), {
          headers: { authorization: auth.authorizationToken },
        });
        if (readProbe.status !== 404 && !readProbe.ok) throw new Error("b2_read_permission_missing");
        if (readProbe.body) await readProbe.body.cancel();
        return json({ service: "NewsTally Translation Gateway", status: "ready", ready: true, storage: "Backblaze B2", storage_read: "ok", storage_write: "ok", database: database ? "ok" : "unavailable", window_hours: 2 });
      } catch {
        return json({ service: "NewsTally Translation Gateway", status: "dependency_check_failed", ready: false, storage_read: "unverified", storage_write: "unverified", database: "unverified", window_hours: 2 }, 503);
      }
    }
    if (url.pathname === "/v1/ingest" && request.method === "POST") {
      try { return await handleIngest(request, env); } catch { return json({ error: "ingest_failed" }, 502); }
    }
    if (url.pathname === "/internal/claim" && request.method === "GET") {
      try { return await handleClaim(request, env); } catch { return json({ error: "claim_failed" }, 502); }
    }
    if (url.pathname === "/internal/complete" && request.method === "POST") {
      try { return await handleComplete(request, env); } catch { return json({ error: "complete_failed" }, 502); }
    }
    if (url.pathname === "/internal/fail" && request.method === "POST") {
      try { return await handleFail(request, env); } catch { return json({ error: "fail_record_failed" }, 502); }
    }
    const match = url.pathname.match(/^\/v1\/articles\/([A-Za-z0-9_-]{1,160})$/);
    if (match && request.method === "GET") return handleRead(request, env, match[1]);
    return json({ error: "not_found" }, 404);
  },
};
