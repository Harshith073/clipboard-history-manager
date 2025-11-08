# Clipboard History Manager

A lightweight, cross-platform clipboard history manager built with Python and tkinter. This application continuously monitors your system clipboard, stores everything you copy (text and images), and provides a searchable graphical interface to quickly find and reuse any previous clipboard entry.

## Features

### Core Features
- **Continuous Clipboard Monitoring**: Automatically detects and saves everything you copy
- **Text and Image Support**: Handles both text content and images from clipboard
- **Searchable History**: Quickly find previous clipboard entries with real-time search
- **Re-copy Capability**: One-click to copy any historical entry back to clipboard
- **Persistent Storage**: SQLite database ensures your history is preserved between sessions

### Advanced Features
- **Tags**: Organize clipboard entries with custom tags for easy categorization
- **Favorites**: Mark important entries as favorites for quick access
- **Pinned Entries**: Pin frequently-used entries to keep them at the top
- **Secure Deletion**: Option to securely overwrite sensitive data before deletion
- **Statistics**: View insights about your clipboard usage
- **Filters**: Filter by favorites, tags, or search terms

### Privacy & Performance
- **Completely Offline**: All data stored locally, no internet connection required
- **Privacy-Focused**: Your clipboard data never leaves your machine
- **Lightweight**: Minimal resource usage with efficient database storage
- **Cross-Platform**: Works on Windows, macOS, and Linux

## Screenshots

*The GUI shows your clipboard history with timestamps, content previews, and action buttons for each entry. Pinned items appear at the top with a 📌 icon, and favorites are marked with a ⭐.*

## Installation

### Requirements
- Python 3.7 or higher
- pip (Python package manager)

### Setup

1. **Clone or download this repository**
   ```bash
   git clone https://github.com/yourusername/clipboard-history-manager.git
   cd clipboard-history-manager
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

   The required packages are:
   - `pillow` - Image processing and clipboard image support
   - `pyperclip` - Cross-platform clipboard access
   - `pynput` - Keyboard and clipboard monitoring

3. **Run the application**
   ```bash
   python main.py
   ```

## Usage

### Basic Usage

1. **Start the application**
   ```bash
   python main.py
   ```

2. **The application will:**
   - Open a GUI window showing your clipboard history
   - Start monitoring your clipboard in the background
   - Automatically save new clipboard entries

3. **Copy anything** (text or images) and it will appear in the history

4. **To reuse a clipboard entry:**
   - Find it in the list (use search if needed)
   - Click the "Copy" button
   - The content is now back in your clipboard

### Advanced Usage

#### Command-Line Options

```bash
# Use a custom database file
python main.py --db /path/to/custom_database.db

# Use simple text-only mode (lower resource usage)
python main.py --simple

# Combine options
python main.py --db my_clipboard.db --simple
```

#### Search and Filters

- **Search**: Type in the search box to filter entries by content
- **Favorites Only**: Check the checkbox to show only favorited entries
- **Tag Filter**: Select a tag from the dropdown to filter by tag
- **Clear Filters**: Click "Clear Filters" to reset all filters

#### Managing Entries

Each entry has action buttons:

- **Copy**: Copy this entry back to clipboard
- **☆/★**: Toggle favorite status
- **Pin/Unpin**: Pin entry to keep it at the top
- **Tag**: Add or remove tags for this entry
- **Delete**: Delete the entry (with option for secure deletion)

#### Tags

1. Click the "Tag" button on any entry
2. In the dialog, click "Add Tag"
3. Enter a tag name (e.g., "work", "code", "important")
4. Tags appear below the entry and can be used for filtering

#### Secure Deletion

When deleting entries or clearing all history, you'll be prompted:
- **Yes (Normal)**: Regular deletion
- **No (Secure)**: Overwrites data with random content before deletion
- **Cancel**: Don't delete

Use secure deletion for sensitive information like passwords or confidential data.

#### Statistics

Click the "Statistics" button to view:
- Total number of clipboard entries
- Breakdown of text vs. image entries
- Count of favorites and pinned items
- Total number of tags

## Project Structure

```
clipboard-history-manager/
├── main.py                 # Main entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── .gitignore            # Git ignore rules
└── src/
    ├── __init__.py       # Package initialization
    ├── app.py            # Main application controller
    ├── database.py       # SQLite database layer
    ├── clipboard_monitor.py  # Clipboard monitoring service
    └── gui.py            # tkinter GUI implementation
```

## How It Works

### Architecture

1. **Database Layer** (`database.py`)
   - SQLite database with three tables:
     - `clipboard_entries`: Stores clipboard content, timestamps, and metadata
     - `tags`: Stores unique tag names
     - `entry_tags`: Links entries to tags (many-to-many relationship)
   - Provides methods for adding, retrieving, updating, and deleting entries
   - Supports advanced queries with filters and search

2. **Clipboard Monitor** (`clipboard_monitor.py`)
   - Runs in a background thread
   - Polls clipboard every 0.5 seconds
   - Detects changes by comparing content hashes
   - Supports both text and image content
   - Two implementations:
     - `ClipboardMonitor`: Full-featured with image support
     - `SimpleClipboardMonitor`: Text-only, lower resource usage

3. **GUI** (`gui.py`)
   - Built with tkinter for cross-platform compatibility
   - Scrollable list of clipboard entries
   - Real-time search and filtering
   - Auto-refreshes every 2 seconds
   - Displays text content and image thumbnails
   - Tag management dialog

4. **Application Controller** (`app.py`)
   - Coordinates database, monitor, and GUI
   - Handles application lifecycle
   - Graceful shutdown on exit signals

### Data Flow

```
User copies something
    ↓
Clipboard Monitor detects change
    ↓
Content saved to SQLite Database
    ↓
GUI auto-refreshes and shows new entry
    ↓
User can search, tag, favorite, or re-copy
```

## Database Schema

### clipboard_entries
- `id`: Primary key
- `content_type`: 'text' or 'image'
- `content_text`: Text content (NULL for images)
- `content_image`: Binary image data (NULL for text)
- `timestamp`: When entry was created
- `is_favorite`: Boolean flag
- `is_pinned`: Boolean flag
- `copy_count`: How many times this has been copied
- `last_used`: Last time this entry was re-copied

### tags
- `id`: Primary key
- `name`: Unique tag name

### entry_tags
- `entry_id`: Foreign key to clipboard_entries
- `tag_id`: Foreign key to tags
- Composite primary key on (entry_id, tag_id)

## Performance Considerations

- **Database Indexes**: Created on timestamp, favorite, and pinned columns for fast queries
- **Duplicate Prevention**: Identical consecutive entries are merged (increments copy_count instead)
- **Image Thumbnails**: Large images are automatically resized for display
- **Auto-refresh**: GUI refreshes every 2 seconds to show new entries
- **Efficient Polling**: Clipboard checked every 0.5 seconds with hash comparison

## Privacy and Security

### What's Stored
- All clipboard content (text and images) is stored locally in `clipboard_history.db`
- Timestamps and metadata (favorites, pins, tags)
- No data is sent to any external servers

### Security Features
- **Secure Deletion**: Overwrites content before deletion
- **Local Storage**: Database stored on your machine only
- **No Network**: Application works completely offline
- **Sensitive Data**: Use secure deletion for passwords, keys, or confidential information

### Recommendations
- Don't copy sensitive data if you're concerned about local storage
- Use secure deletion for any sensitive entries
- The database file is unencrypted - keep your machine secure
- You can exclude certain applications from being monitored (requires custom modification)

## Troubleshooting

### Image Support Not Working

If images aren't being captured:
1. Make sure Pillow is installed: `pip install pillow`
2. On Windows, you may need: `pip install pywin32`
3. Try running with `--simple` flag for text-only mode

### "Module not found" errors

Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### GUI not appearing

Make sure tkinter is installed:
- **Ubuntu/Debian**: `sudo apt-get install python3-tk`
- **Fedora**: `sudo dnf install python3-tkinter`
- **macOS**: Usually included with Python
- **Windows**: Usually included with Python

### High CPU Usage

If CPU usage is high:
1. Use `--simple` mode: `python main.py --simple`
2. Reduce polling frequency by editing `clipboard_monitor.py` (increase `poll_interval`)

## Customization

### Changing Polling Interval

Edit `src/app.py` and modify the `poll_interval` parameter:

```python
self.monitor = ClipboardMonitor(
    callback=self._on_clipboard_change,
    poll_interval=1.0  # Change from 0.5 to 1.0 second
)
```

### Changing GUI Refresh Rate

Edit `src/gui.py` in the `_auto_refresh` method:

```python
self.root.after(5000, self._auto_refresh)  # Change from 2000 to 5000ms
```

### Limiting History Size

Add to `src/app.py` in the `_on_clipboard_change` method:

```python
# Keep only last 1000 entries
stats = self.db.get_statistics()
if stats['total_entries'] > 1000:
    # Delete oldest entries
    # Add custom deletion logic here
```

## Contributing

Contributions are welcome! Here are some ideas:

- [ ] Add keyboard shortcuts for quick access
- [ ] Implement clipboard entry expiration/auto-cleanup
- [ ] Add export/import functionality
- [ ] Support for more clipboard formats (files, URLs)
- [ ] System tray icon with quick access menu
- [ ] Hotkey to show/hide window
- [ ] Cloud sync option (optional, with encryption)
- [ ] Dark mode theme
- [ ] Configurable ignore patterns (e.g., don't save passwords)

## License

MIT License - Feel free to use, modify, and distribute this software.

## Acknowledgments

Built with:
- Python 3
- tkinter (GUI framework)
- SQLite (database)
- Pillow (image processing)
- pyperclip (clipboard access)
- pynput (system monitoring)

## Support

For issues, questions, or suggestions:
1. Check the Troubleshooting section
2. Review existing issues on GitHub
3. Open a new issue with details about your problem

---

**Note**: This application monitors your clipboard continuously. Be mindful of what you copy, especially sensitive information. Use secure deletion for any confidential data.
