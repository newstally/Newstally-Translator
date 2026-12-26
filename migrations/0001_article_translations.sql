-- Translation metadata only. Article text and translated payloads remain in private Backblaze B2.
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
