CREATE TABLE IF NOT EXISTS article_translations (
  article_id TEXT NOT NULL,
  target_lang TEXT NOT NULL,
  source_lang TEXT,
  object_key TEXT NOT NULL,
  translated_at_ms INTEGER NOT NULL,
  source_published_at_ms INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'ready',
  PRIMARY KEY (article_id, target_lang)
);

CREATE INDEX IF NOT EXISTS idx_article_translations_recent
  ON article_translations(translated_at_ms DESC);

CREATE TABLE IF NOT EXISTS translation_jobs (
  job_id TEXT PRIMARY KEY,
  article_id TEXT NOT NULL,
  target_lang TEXT NOT NULL,
  source_lang TEXT NOT NULL,
  source_object_key TEXT NOT NULL,
  source_published_at_ms INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  attempts INTEGER NOT NULL DEFAULT 0,
  lease_until_ms INTEGER NOT NULL DEFAULT 0,
  created_at_ms INTEGER NOT NULL,
  updated_at_ms INTEGER NOT NULL,
  last_error TEXT,
  UNIQUE(article_id, target_lang)
);

CREATE INDEX IF NOT EXISTS idx_translation_jobs_claim
  ON translation_jobs(status, lease_until_ms, created_at_ms);

CREATE INDEX IF NOT EXISTS idx_translation_jobs_article
  ON translation_jobs(article_id, target_lang);
