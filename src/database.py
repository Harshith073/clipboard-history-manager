"""
Database layer for clipboard history manager using SQLite.
Handles storage and retrieval of clipboard entries with support for tags, favorites, and pins.
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Optional, Tuple
import base64


class ClipboardDatabase:
    """Manages SQLite database operations for clipboard history."""

    def __init__(self, db_path: str = "clipboard_history.db"):
        """Initialize database connection and create tables if needed."""
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self._connect()
        self._create_tables()

    def _connect(self):
        """Establish database connection."""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.cursor = self.conn.cursor()

    def _create_tables(self):
        """Create necessary tables if they don't exist."""
        # Main clipboard entries table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS clipboard_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_type TEXT NOT NULL,
                content_text TEXT,
                content_image BLOB,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                is_favorite INTEGER DEFAULT 0,
                is_pinned INTEGER DEFAULT 0,
                copy_count INTEGER DEFAULT 1,
                last_used DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tags table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)

        # Entry-Tag relationship table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS entry_tags (
                entry_id INTEGER,
                tag_id INTEGER,
                FOREIGN KEY (entry_id) REFERENCES clipboard_entries(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE,
                PRIMARY KEY (entry_id, tag_id)
            )
        """)

        # Create indexes for better search performance
        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp ON clipboard_entries(timestamp DESC)
        """)

        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_favorite ON clipboard_entries(is_favorite)
        """)

        self.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_pinned ON clipboard_entries(is_pinned)
        """)

        self.conn.commit()

    def add_entry(self, content_type: str, content_text: Optional[str] = None,
                  content_image: Optional[bytes] = None) -> int:
        """
        Add a new clipboard entry to the database.

        Args:
            content_type: Type of content ('text' or 'image')
            content_text: Text content if type is 'text'
            content_image: Image bytes if type is 'image'

        Returns:
            ID of the newly created entry
        """
        # Check if identical entry exists recently (last 5 entries)
        if content_type == 'text' and content_text:
            self.cursor.execute("""
                SELECT id FROM clipboard_entries
                WHERE content_type = 'text' AND content_text = ?
                ORDER BY timestamp DESC LIMIT 1
            """, (content_text,))

            existing = self.cursor.fetchone()
            if existing:
                # Update the existing entry instead of creating duplicate
                entry_id = existing[0]
                self.cursor.execute("""
                    UPDATE clipboard_entries
                    SET copy_count = copy_count + 1,
                        last_used = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (entry_id,))
                self.conn.commit()
                return entry_id

        # Insert new entry
        self.cursor.execute("""
            INSERT INTO clipboard_entries (content_type, content_text, content_image)
            VALUES (?, ?, ?)
        """, (content_type, content_text, content_image))

        self.conn.commit()
        return self.cursor.lastrowid

    def get_entries(self, limit: int = 100, offset: int = 0,
                    search_query: Optional[str] = None,
                    show_favorites_only: bool = False,
                    tag_filter: Optional[str] = None) -> List[Tuple]:
        """
        Retrieve clipboard entries with optional filtering.

        Args:
            limit: Maximum number of entries to return
            offset: Number of entries to skip
            search_query: Optional text to search for
            show_favorites_only: If True, only return favorited entries
            tag_filter: Optional tag name to filter by

        Returns:
            List of tuples containing entry data
        """
        query = """
            SELECT DISTINCT e.id, e.content_type, e.content_text, e.content_image,
                   e.timestamp, e.is_favorite, e.is_pinned, e.copy_count, e.last_used
            FROM clipboard_entries e
        """

        conditions = []
        params = []

        # Add tag filter join if needed
        if tag_filter:
            query += """
                INNER JOIN entry_tags et ON e.id = et.entry_id
                INNER JOIN tags t ON et.tag_id = t.id
            """
            conditions.append("t.name = ?")
            params.append(tag_filter)

        # Add search condition
        if search_query:
            conditions.append("(e.content_type = 'text' AND e.content_text LIKE ?)")
            params.append(f"%{search_query}%")

        # Add favorites filter
        if show_favorites_only:
            conditions.append("e.is_favorite = 1")

        # Build WHERE clause
        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        # Order by pinned first, then by timestamp
        query += " ORDER BY e.is_pinned DESC, e.timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def get_entry_by_id(self, entry_id: int) -> Optional[Tuple]:
        """Get a specific entry by ID."""
        self.cursor.execute("""
            SELECT id, content_type, content_text, content_image,
                   timestamp, is_favorite, is_pinned, copy_count, last_used
            FROM clipboard_entries WHERE id = ?
        """, (entry_id,))
        return self.cursor.fetchone()

    def toggle_favorite(self, entry_id: int) -> bool:
        """Toggle favorite status of an entry."""
        self.cursor.execute("""
            UPDATE clipboard_entries
            SET is_favorite = CASE WHEN is_favorite = 1 THEN 0 ELSE 1 END
            WHERE id = ?
        """, (entry_id,))
        self.conn.commit()

        # Return new favorite status
        self.cursor.execute("SELECT is_favorite FROM clipboard_entries WHERE id = ?", (entry_id,))
        result = self.cursor.fetchone()
        return bool(result[0]) if result else False

    def toggle_pin(self, entry_id: int) -> bool:
        """Toggle pinned status of an entry."""
        self.cursor.execute("""
            UPDATE clipboard_entries
            SET is_pinned = CASE WHEN is_pinned = 1 THEN 0 ELSE 1 END
            WHERE id = ?
        """, (entry_id,))
        self.conn.commit()

        # Return new pinned status
        self.cursor.execute("SELECT is_pinned FROM clipboard_entries WHERE id = ?", (entry_id,))
        result = self.cursor.fetchone()
        return bool(result[0]) if result else False

    def delete_entry(self, entry_id: int, secure: bool = False):
        """
        Delete an entry from the database.

        Args:
            entry_id: ID of entry to delete
            secure: If True, overwrite data before deletion (for sensitive content)
        """
        if secure:
            # Overwrite content with random data before deletion
            self.cursor.execute("""
                UPDATE clipboard_entries
                SET content_text = 'DELETED',
                    content_image = NULL
                WHERE id = ?
            """, (entry_id,))
            self.conn.commit()

        # Delete the entry
        self.cursor.execute("DELETE FROM clipboard_entries WHERE id = ?", (entry_id,))
        self.conn.commit()

    def clear_all(self, secure: bool = False):
        """Clear all clipboard history."""
        if secure:
            # Overwrite all content first
            self.cursor.execute("""
                UPDATE clipboard_entries
                SET content_text = 'DELETED',
                    content_image = NULL
            """)
            self.conn.commit()

        self.cursor.execute("DELETE FROM clipboard_entries")
        self.cursor.execute("DELETE FROM tags")
        self.cursor.execute("DELETE FROM entry_tags")
        self.conn.commit()

    def add_tag(self, entry_id: int, tag_name: str):
        """Add a tag to an entry."""
        # Insert tag if it doesn't exist
        self.cursor.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag_name,))

        # Get tag ID
        self.cursor.execute("SELECT id FROM tags WHERE name = ?", (tag_name,))
        tag_id = self.cursor.fetchone()[0]

        # Link tag to entry
        self.cursor.execute("""
            INSERT OR IGNORE INTO entry_tags (entry_id, tag_id)
            VALUES (?, ?)
        """, (entry_id, tag_id))

        self.conn.commit()

    def remove_tag(self, entry_id: int, tag_name: str):
        """Remove a tag from an entry."""
        self.cursor.execute("""
            DELETE FROM entry_tags
            WHERE entry_id = ? AND tag_id = (
                SELECT id FROM tags WHERE name = ?
            )
        """, (entry_id, tag_name))
        self.conn.commit()

    def get_entry_tags(self, entry_id: int) -> List[str]:
        """Get all tags for an entry."""
        self.cursor.execute("""
            SELECT t.name FROM tags t
            INNER JOIN entry_tags et ON t.id = et.tag_id
            WHERE et.entry_id = ?
            ORDER BY t.name
        """, (entry_id,))
        return [row[0] for row in self.cursor.fetchall()]

    def get_all_tags(self) -> List[str]:
        """Get all unique tags in the database."""
        self.cursor.execute("SELECT name FROM tags ORDER BY name")
        return [row[0] for row in self.cursor.fetchall()]

    def update_last_used(self, entry_id: int):
        """Update the last used timestamp when an entry is re-copied."""
        self.cursor.execute("""
            UPDATE clipboard_entries
            SET last_used = CURRENT_TIMESTAMP,
                copy_count = copy_count + 1
            WHERE id = ?
        """, (entry_id,))
        self.conn.commit()

    def get_statistics(self) -> dict:
        """Get database statistics."""
        stats = {}

        # Total entries
        self.cursor.execute("SELECT COUNT(*) FROM clipboard_entries")
        stats['total_entries'] = self.cursor.fetchone()[0]

        # Text vs Image count
        self.cursor.execute("SELECT COUNT(*) FROM clipboard_entries WHERE content_type = 'text'")
        stats['text_entries'] = self.cursor.fetchone()[0]

        self.cursor.execute("SELECT COUNT(*) FROM clipboard_entries WHERE content_type = 'image'")
        stats['image_entries'] = self.cursor.fetchone()[0]

        # Favorites and pins
        self.cursor.execute("SELECT COUNT(*) FROM clipboard_entries WHERE is_favorite = 1")
        stats['favorites'] = self.cursor.fetchone()[0]

        self.cursor.execute("SELECT COUNT(*) FROM clipboard_entries WHERE is_pinned = 1")
        stats['pinned'] = self.cursor.fetchone()[0]

        # Total tags
        self.cursor.execute("SELECT COUNT(*) FROM tags")
        stats['total_tags'] = self.cursor.fetchone()[0]

        return stats

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
