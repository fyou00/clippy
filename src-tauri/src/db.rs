use std::fs;
use std::path::Path;
use std::sync::Mutex;

use chrono::Utc;
use rusqlite::{params, params_from_iter, Connection, OptionalExtension, Row, ToSql};

use crate::classifier::{classify_text, hash_bytes, make_preview};
use crate::models::{ClipItem, NewClip};

const MAX_UNPINNED_ITEMS: i64 = 200;

pub struct ClipDb {
    conn: Mutex<Connection>,
}

impl ClipDb {
    pub fn open(path: &Path) -> Result<Self, String> {
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent).map_err(|e| format!("create db dir: {e}"))?;
        }
        let conn = Connection::open(path).map_err(|e| format!("open sqlite: {e}"))?;
        Self::init_schema(&conn)?;
        Ok(Self {
            conn: Mutex::new(conn),
        })
    }

    #[cfg(test)]
    pub fn open_in_memory() -> Result<Self, String> {
        let conn = Connection::open_in_memory().map_err(|e| format!("open memory db: {e}"))?;
        Self::init_schema(&conn)?;
        Ok(Self {
            conn: Mutex::new(conn),
        })
    }

    fn init_schema(conn: &Connection) -> Result<(), String> {
        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS clips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                content TEXT NOT NULL,
                preview TEXT NOT NULL,
                image_data_url TEXT,
                color_hex TEXT,
                content_hash TEXT NOT NULL UNIQUE,
                char_count INTEGER NOT NULL DEFAULT 0,
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_clips_order ON clips (pinned DESC, updated_at DESC);",
        )
        .map_err(|e| format!("init schema: {e}"))
    }

    fn row_to_clip(row: &Row<'_>) -> rusqlite::Result<ClipItem> {
        Ok(ClipItem {
            id: row.get(0)?,
            kind: row.get(1)?,
            content: row.get(2)?,
            preview: row.get(3)?,
            image_data_url: row.get(4)?,
            color_hex: row.get(5)?,
            content_hash: row.get(6)?,
            char_count: row.get(7)?,
            pinned: row.get::<_, i64>(8)? != 0,
            created_at: row.get(9)?,
            updated_at: row.get(10)?,
        })
    }

    fn fetch_by_id(conn: &Connection, id: i64) -> Result<Option<ClipItem>, String> {
        conn.query_row(
            "SELECT id, kind, content, preview, image_data_url, color_hex, content_hash, char_count, pinned, created_at, updated_at
             FROM clips WHERE id = ?1",
            params![id],
            Self::row_to_clip,
        )
        .optional()
        .map_err(|e| format!("fetch clip {id}: {e}"))
    }

    pub fn upsert_clip(&self, item: NewClip) -> Result<ClipItem, String> {
        self.upsert_clip_with_limit(item, MAX_UNPINNED_ITEMS as usize)
    }

    pub fn upsert_clip_with_limit(
        &self,
        item: NewClip,
        max_unpinned: usize,
    ) -> Result<ClipItem, String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
        let now = Utc::now().timestamp_millis();

        let existing_id: Option<i64> = conn
            .query_row(
                "SELECT id FROM clips WHERE content_hash = ?1",
                params![item.content_hash],
                |r| r.get(0),
            )
            .optional()
            .map_err(|e| format!("lookup hash: {e}"))?;

        if let Some(id) = existing_id {
            conn.execute(
                "UPDATE clips SET updated_at = ?1 WHERE id = ?2",
                params![now, id],
            )
            .map_err(|e| format!("bump clip {id}: {e}"))?;
            return Self::fetch_by_id(&conn, id)?
                .ok_or_else(|| "bumped clip missing".to_string());
        }

        conn.execute(
            "INSERT INTO clips (kind, content, preview, image_data_url, color_hex, content_hash, char_count, pinned, created_at, updated_at)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10)",
            params![
                item.kind,
                item.content,
                item.preview,
                item.image_data_url,
                item.color_hex,
                item.content_hash,
                item.char_count,
                if item.pinned { 1i64 } else { 0i64 },
                now,
                now
            ],
        )
        .map_err(|e| format!("insert clip: {e}"))?;

        let new_id = conn.last_insert_rowid();

        conn.execute(
            "DELETE FROM clips WHERE pinned = 0 AND id NOT IN (
                SELECT id FROM clips WHERE pinned = 0 ORDER BY updated_at DESC LIMIT ?1
            )",
            params![max_unpinned as i64],
        )
        .map_err(|e| format!("prune clips: {e}"))?;

        Self::fetch_by_id(&conn, new_id)?
            .ok_or_else(|| "inserted clip missing".to_string())
    }

    pub fn prune_unpinned(&self, max_unpinned: usize) -> Result<usize, String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
        let count = conn
            .execute(
                "DELETE FROM clips WHERE pinned = 0 AND id NOT IN (
                    SELECT id FROM clips WHERE pinned = 0 ORDER BY updated_at DESC LIMIT ?1
                )",
                params![max_unpinned as i64],
            )
            .map_err(|e| format!("prune unpinned: {e}"))?;
        Ok(count)
    }

    pub fn touch_clip(&self, id: i64) -> Result<ClipItem, String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
        let now = Utc::now().timestamp_millis();
        conn.execute(
            "UPDATE clips SET updated_at = ?1 WHERE id = ?2",
            params![now, id],
        )
        .map_err(|e| format!("touch clip {id}: {e}"))?;
        Self::fetch_by_id(&conn, id)?
            .ok_or_else(|| format!("clip {id} not found"))
    }

    pub fn get_clip(&self, id: i64) -> Result<Option<ClipItem>, String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
        Self::fetch_by_id(&conn, id)
    }

    pub fn list_clips(&self, query: Option<&str>, kind: Option<&str>) -> Result<Vec<ClipItem>, String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;

        let mut conditions: Vec<String> = Vec::new();
        let mut owned_params: Vec<String> = Vec::new();

        if let Some(k) = kind.map(str::trim).filter(|k| !k.is_empty() && *k != "all") {
            if k == "pinned" || k == "starred" {
                conditions.push("pinned = 1".to_string());
            } else {
                owned_params.push(k.to_string());
                conditions.push(format!("kind = ?{}", owned_params.len()));
            }
        }

        if let Some(q) = query.map(str::trim).filter(|q| !q.is_empty()) {
            let pattern = format!("%{}%", q.to_lowercase());
            owned_params.push(pattern);
            let idx = owned_params.len();
            conditions.push(format!(
                "(LOWER(content) LIKE ?{idx} OR LOWER(preview) LIKE ?{idx})"
            ));
        }

        let where_sql = if conditions.is_empty() {
            String::new()
        } else {
            format!("WHERE {}", conditions.join(" AND "))
        };

        let sql = format!(
            "SELECT id, kind, content, preview, image_data_url, color_hex, content_hash, char_count, pinned, created_at, updated_at
             FROM clips {where_sql}
             ORDER BY pinned DESC, updated_at DESC
             LIMIT 200"
        );

        let mut stmt = conn.prepare(&sql).map_err(|e| format!("prepare list: {e}"))?;
        let param_refs: Vec<&dyn ToSql> = owned_params.iter().map(|s| s as &dyn ToSql).collect();
        let rows = stmt
            .query_map(params_from_iter(param_refs), Self::row_to_clip)
            .map_err(|e| format!("query list: {e}"))?;

        let mut items = Vec::new();
        for row in rows {
            items.push(row.map_err(|e| format!("map clip row: {e}"))?);
        }
        Ok(items)
    }

    pub fn toggle_pin(&self, id: i64) -> Result<ClipItem, String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
        let updated = conn
            .execute(
                "UPDATE clips SET pinned = CASE WHEN pinned = 0 THEN 1 ELSE 0 END WHERE id = ?1",
                params![id],
            )
            .map_err(|e| format!("toggle pin {id}: {e}"))?;
        if updated == 0 {
            return Err(format!("clip {id} not found"));
        }
        Self::fetch_by_id(&conn, id)?
            .ok_or_else(|| format!("clip {id} missing after pin toggle"))
    }

    pub fn delete_clip(&self, id: i64) -> Result<(), String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
        conn.execute("DELETE FROM clips WHERE id = ?1", params![id])
            .map_err(|e| format!("delete clip {id}: {e}"))?;
        Ok(())
    }

    pub fn clear_unpinned(&self) -> Result<usize, String> {
        let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
        let count = conn
            .execute("DELETE FROM clips WHERE pinned = 0", [])
            .map_err(|e| format!("clear unpinned: {e}"))?;
        Ok(count)
    }

    pub fn seed_if_empty(&self) -> Result<(), String> {
        let count: i64 = {
            let conn = self.conn.lock().map_err(|e| format!("db lock: {e}"))?;
            conn.query_row("SELECT COUNT(*) FROM clips", [], |r| r.get(0))
                .map_err(|e| format!("count clips: {e}"))?
        };
        if count > 0 {
            return Ok(());
        }

        let samples: &[(&str, bool)] = &[
            ("#10B981", false),
            (
                "fn spring_pop(scale: f32) -> f32 {\n    let stiffness = 460.0;\n    scale * stiffness.sqrt()\n}",
                false,
            ),
            ("https://v2.tauri.app", false),
            ("#6366F1", true),
            (
                "Welcome to Clippy! Copy text, links, colors, code, or screenshots — press ⇧⌘V anytime to open.",
                true,
            ),
        ];

        for (content, pinned) in samples {
            let (kind, color_hex) = classify_text(content);
            self.upsert_clip(NewClip {
                kind,
                content: (*content).to_string(),
                preview: make_preview(content),
                image_data_url: None,
                color_hex,
                content_hash: hash_bytes(content.as_bytes()),
                char_count: content.chars().count() as i64,
                pinned: *pinned,
            })?;
        }

        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_clip(content: &str) -> NewClip {
        let (kind, color_hex) = classify_text(content);
        NewClip {
            kind,
            content: content.to_string(),
            preview: make_preview(content),
            image_data_url: None,
            color_hex,
            content_hash: hash_bytes(content.as_bytes()),
            char_count: content.chars().count() as i64,
            pinned: false,
        }
    }

    #[test]
    fn insert_and_deduplicate_preserves_pin() {
        let db = ClipDb::open_in_memory().unwrap();
        let first = db.upsert_clip(sample_clip("hello world")).unwrap();
        let pinned = db.toggle_pin(first.id).unwrap();
        assert!(pinned.pinned);

        std::thread::sleep(std::time::Duration::from_millis(5));
        let bumped = db.upsert_clip(sample_clip("hello world")).unwrap();
        assert_eq!(bumped.id, first.id);
        assert!(bumped.pinned);
        assert!(bumped.updated_at >= pinned.updated_at);
    }

    #[test]
    fn search_filter_and_clear_unpinned() {
        let db = ClipDb::open_in_memory().unwrap();
        let a = db.upsert_clip(sample_clip("#FF5733")).unwrap();
        let _b = db.upsert_clip(sample_clip("https://rust-lang.org")).unwrap();
        db.toggle_pin(a.id).unwrap();

        let colors = db.list_clips(None, Some("color")).unwrap();
        assert_eq!(colors.len(), 1);
        assert_eq!(colors[0].color_hex.as_deref(), Some("#FF5733"));

        let searched = db.list_clips(Some("rust"), None).unwrap();
        assert_eq!(searched.len(), 1);

        let cleared = db.clear_unpinned().unwrap();
        assert_eq!(cleared, 1);
        assert_eq!(db.list_clips(None, None).unwrap().len(), 1);
    }
}
