use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct ClipItem {
    pub id: i64,
    pub kind: String,
    pub content: String,
    pub preview: String,
    pub image_data_url: Option<String>,
    pub color_hex: Option<String>,
    pub content_hash: String,
    pub char_count: i64,
    pub pinned: bool,
    pub created_at: i64,
    pub updated_at: i64,
}

#[derive(Debug, Clone)]
pub struct NewClip {
    pub kind: String,
    pub content: String,
    pub preview: String,
    pub image_data_url: Option<String>,
    pub color_hex: Option<String>,
    pub content_hash: String,
    pub char_count: i64,
    pub pinned: bool,
}
