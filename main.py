#!/usr/bin/env python3
"""
Clipboard History Manager - Main Entry Point

A lightweight, cross-platform clipboard history manager built with Python and tkinter.
Stores everything you copy, maintains searchable history, and lets you quickly reuse
any previous text or image through a graphical interface.

Features:
- Continuous clipboard monitoring
- Text and image support
- Searchable history
- Tags, favorites, and pinned entries
- Secure deletion option
- SQLite database for persistence
- Completely offline and privacy-focused

Usage:
    python main.py              # Run with default settings
    python main.py --db mydb.db # Use custom database file
    python main.py --simple     # Use simple text-only mode
"""

from src.app import main

if __name__ == '__main__':
    main()
