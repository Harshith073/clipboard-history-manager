"""
Graphical User Interface for Clipboard History Manager using tkinter.
Features: Search, favorites, tags, pinned entries, and secure deletion.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk
import io
from datetime import datetime
from typing import Optional, Callable
import pyperclip


class ClipboardGUI:
    """Main GUI for clipboard history manager."""

    def __init__(self, db, on_copy_callback: Optional[Callable] = None):
        """
        Initialize the GUI.

        Args:
            db: Database instance
            on_copy_callback: Callback function when user re-copies an entry
        """
        self.db = db
        self.on_copy_callback = on_copy_callback

        # Create main window
        self.root = tk.Tk()
        self.root.title("Clipboard History Manager")
        self.root.geometry("900x700")

        # Configure grid weight
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Current filters
        self.current_search = ""
        self.current_tag_filter = None
        self.show_favorites_only = False

        # Store image references to prevent garbage collection
        self.image_references = {}

        self._create_widgets()
        self._load_entries()

        # Refresh entries every 2 seconds
        self.root.after(2000, self._auto_refresh)

    def _create_widgets(self):
        """Create all GUI widgets."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.grid_rowconfigure(2, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # Title
        title_label = ttk.Label(main_frame, text="Clipboard History",
                                font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 10), sticky=tk.W)

        # Toolbar frame
        toolbar_frame = ttk.Frame(main_frame)
        toolbar_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))

        # Search box
        ttk.Label(toolbar_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self._on_search_changed())
        search_entry = ttk.Entry(toolbar_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=(0, 10))

        # Favorites filter
        self.favorites_var = tk.BooleanVar()
        favorites_check = ttk.Checkbutton(toolbar_frame, text="Favorites Only",
                                          variable=self.favorites_var,
                                          command=self._on_filter_changed)
        favorites_check.pack(side=tk.LEFT, padx=(0, 10))

        # Tag filter dropdown
        ttk.Label(toolbar_frame, text="Tag:").pack(side=tk.LEFT, padx=(0, 5))
        self.tag_filter_var = tk.StringVar()
        self.tag_filter_combo = ttk.Combobox(toolbar_frame, textvariable=self.tag_filter_var,
                                             width=15, state="readonly")
        self.tag_filter_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.tag_filter_combo.bind('<<ComboboxSelected>>', lambda e: self._on_filter_changed())
        self._update_tag_filter_list()

        # Clear filters button
        clear_btn = ttk.Button(toolbar_frame, text="Clear Filters",
                               command=self._clear_filters)
        clear_btn.pack(side=tk.LEFT, padx=(0, 10))

        # Statistics button
        stats_btn = ttk.Button(toolbar_frame, text="Statistics",
                               command=self._show_statistics)
        stats_btn.pack(side=tk.LEFT, padx=(0, 10))

        # Clear all button
        clear_all_btn = ttk.Button(toolbar_frame, text="Clear All",
                                    command=self._clear_all_entries)
        clear_all_btn.pack(side=tk.RIGHT)

        # Create scrollable frame for entries
        self._create_scrollable_frame(main_frame)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var,
                               relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(5, 0))

    def _create_scrollable_frame(self, parent):
        """Create a scrollable frame for clipboard entries."""
        # Frame with scrollbar
        container = ttk.Frame(parent)
        container.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Canvas and scrollbar
        self.canvas = tk.Canvas(container, bg='white')
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_frame = self.canvas.create_window((0, 0), window=self.scrollable_frame,
                                                      anchor="nw")

        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # Bind mousewheel scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_canvas_configure(self, event):
        """Handle canvas resize."""
        self.canvas.itemconfig(self.canvas_frame, width=event.width)

    def _on_mousewheel(self, event):
        """Handle mousewheel scrolling."""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _load_entries(self, limit=50):
        """Load and display clipboard entries."""
        # Clear existing entries
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        self.image_references.clear()

        # Get entries from database
        entries = self.db.get_entries(
            limit=limit,
            search_query=self.current_search if self.current_search else None,
            show_favorites_only=self.show_favorites_only,
            tag_filter=self.current_tag_filter
        )

        if not entries:
            no_data_label = ttk.Label(self.scrollable_frame,
                                      text="No clipboard entries found",
                                      font=("Arial", 12))
            no_data_label.pack(pady=20)
            self.status_var.set("No entries")
            return

        # Display each entry
        for entry in entries:
            self._create_entry_widget(entry)

        self.status_var.set(f"Showing {len(entries)} entries")

    def _create_entry_widget(self, entry):
        """Create a widget for a single clipboard entry."""
        entry_id, content_type, content_text, content_image, timestamp, \
            is_favorite, is_pinned, copy_count, last_used = entry

        # Entry frame
        entry_frame = ttk.Frame(self.scrollable_frame, relief=tk.RAISED, borderwidth=1)
        entry_frame.pack(fill=tk.X, padx=5, pady=5)

        # Header with timestamp and actions
        header_frame = ttk.Frame(entry_frame)
        header_frame.pack(fill=tk.X, padx=5, pady=5)

        # Pinned indicator
        if is_pinned:
            pin_label = ttk.Label(header_frame, text="📌", font=("Arial", 12))
            pin_label.pack(side=tk.LEFT, padx=(0, 5))

        # Favorite indicator
        if is_favorite:
            fav_label = ttk.Label(header_frame, text="⭐", font=("Arial", 12))
            fav_label.pack(side=tk.LEFT, padx=(0, 5))

        # Timestamp
        ts = datetime.fromisoformat(timestamp)
        time_str = ts.strftime("%Y-%m-%d %H:%M:%S")
        time_label = ttk.Label(header_frame, text=time_str, font=("Arial", 9))
        time_label.pack(side=tk.LEFT)

        # Type indicator
        type_label = ttk.Label(header_frame, text=f"[{content_type.upper()}]",
                               font=("Arial", 9, "bold"))
        type_label.pack(side=tk.LEFT, padx=(10, 0))

        # Copy count
        if copy_count > 1:
            count_label = ttk.Label(header_frame, text=f"(copied {copy_count}x)",
                                    font=("Arial", 8), foreground="gray")
            count_label.pack(side=tk.LEFT, padx=(5, 0))

        # Action buttons
        btn_frame = ttk.Frame(header_frame)
        btn_frame.pack(side=tk.RIGHT)

        # Copy button
        copy_btn = ttk.Button(btn_frame, text="Copy", width=8,
                              command=lambda: self._copy_entry(entry_id))
        copy_btn.pack(side=tk.LEFT, padx=2)

        # Favorite button
        fav_text = "★" if is_favorite else "☆"
        fav_btn = ttk.Button(btn_frame, text=fav_text, width=3,
                             command=lambda: self._toggle_favorite(entry_id))
        fav_btn.pack(side=tk.LEFT, padx=2)

        # Pin button
        pin_text = "Unpin" if is_pinned else "Pin"
        pin_btn = ttk.Button(btn_frame, text=pin_text, width=6,
                             command=lambda: self._toggle_pin(entry_id))
        pin_btn.pack(side=tk.LEFT, padx=2)

        # Tag button
        tag_btn = ttk.Button(btn_frame, text="Tag", width=5,
                             command=lambda: self._manage_tags(entry_id))
        tag_btn.pack(side=tk.LEFT, padx=2)

        # Delete button
        del_btn = ttk.Button(btn_frame, text="Delete", width=8,
                             command=lambda: self._delete_entry(entry_id))
        del_btn.pack(side=tk.LEFT, padx=2)

        # Content area
        content_frame = ttk.Frame(entry_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        if content_type == 'text':
            # Text content
            text_widget = tk.Text(content_frame, height=3, wrap=tk.WORD,
                                  font=("Courier", 10))
            text_widget.insert('1.0', content_text)
            text_widget.config(state=tk.DISABLED)
            text_widget.pack(fill=tk.BOTH, expand=True)

        elif content_type == 'image' and content_image:
            # Image content
            try:
                image = Image.open(io.BytesIO(content_image))

                # Resize if too large
                max_width, max_height = 400, 200
                image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

                photo = ImageTk.PhotoImage(image)
                self.image_references[entry_id] = photo

                img_label = ttk.Label(content_frame, image=photo)
                img_label.pack()

            except Exception as e:
                error_label = ttk.Label(content_frame, text=f"Error loading image: {e}")
                error_label.pack()

        # Tags display
        tags = self.db.get_entry_tags(entry_id)
        if tags:
            tags_frame = ttk.Frame(entry_frame)
            tags_frame.pack(fill=tk.X, padx=5, pady=(0, 5))

            ttk.Label(tags_frame, text="Tags:", font=("Arial", 8)).pack(side=tk.LEFT)

            for tag in tags:
                tag_label = ttk.Label(tags_frame, text=f"#{tag}",
                                      font=("Arial", 8), foreground="blue")
                tag_label.pack(side=tk.LEFT, padx=2)

    def _copy_entry(self, entry_id: int):
        """Copy an entry back to clipboard."""
        entry = self.db.get_entry_by_id(entry_id)
        if not entry:
            return

        content_type = entry[1]
        content_text = entry[2]
        content_image = entry[3]

        try:
            if content_type == 'text' and content_text:
                pyperclip.copy(content_text)
                self.status_var.set(f"Copied text to clipboard (ID: {entry_id})")

            elif content_type == 'image' and content_image:
                # For images, we need to use PIL and system clipboard
                from PIL import Image
                import io

                image = Image.open(io.BytesIO(content_image))

                # Use ImageGrab's method to copy to clipboard (Windows/Mac)
                try:
                    # This works on Windows
                    import win32clipboard
                    from io import BytesIO

                    output = BytesIO()
                    image.convert('RGB').save(output, 'BMP')
                    data = output.getvalue()[14:]  # Remove BMP header
                    output.close()

                    win32clipboard.OpenClipboard()
                    win32clipboard.EmptyClipboard()
                    win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
                    win32clipboard.CloseClipboard()

                except ImportError:
                    # Fallback: save to temp file and notify user
                    import tempfile
                    import os

                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
                    image.save(temp_file.name)
                    temp_file.close()

                    messagebox.showinfo("Image Copy",
                                        f"Image saved to: {temp_file.name}\n"
                                        f"Please copy manually.")
                    return

                self.status_var.set(f"Copied image to clipboard (ID: {entry_id})")

            # Update last used timestamp
            self.db.update_last_used(entry_id)

            # Call callback if provided
            if self.on_copy_callback:
                self.on_copy_callback(entry_id)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy: {e}")

    def _toggle_favorite(self, entry_id: int):
        """Toggle favorite status."""
        is_fav = self.db.toggle_favorite(entry_id)
        self.status_var.set(f"Entry {'favorited' if is_fav else 'unfavorited'}")
        self._load_entries()

    def _toggle_pin(self, entry_id: int):
        """Toggle pinned status."""
        is_pinned = self.db.toggle_pin(entry_id)
        self.status_var.set(f"Entry {'pinned' if is_pinned else 'unpinned'}")
        self._load_entries()

    def _manage_tags(self, entry_id: int):
        """Open tag management dialog."""
        dialog = TagDialog(self.root, self.db, entry_id)
        self.root.wait_window(dialog.dialog)
        self._load_entries()
        self._update_tag_filter_list()

    def _delete_entry(self, entry_id: int):
        """Delete an entry with confirmation."""
        response = messagebox.askyesnocancel(
            "Delete Entry",
            "Delete this entry?\n\n"
            "Yes = Normal delete\n"
            "No = Secure delete (overwrite data first)"
        )

        if response is None:
            return  # Cancel

        secure = not response  # No = True (secure), Yes = False (normal)
        self.db.delete_entry(entry_id, secure=secure)
        self.status_var.set(f"Entry deleted ({'securely' if secure else 'normally'})")
        self._load_entries()

    def _clear_all_entries(self):
        """Clear all clipboard history."""
        response = messagebox.askyesnocancel(
            "Clear All",
            "Clear all clipboard history?\n\n"
            "Yes = Normal clear\n"
            "No = Secure clear (overwrite all data first)"
        )

        if response is None:
            return  # Cancel

        secure = not response
        self.db.clear_all(secure=secure)
        self.status_var.set(f"All entries cleared ({'securely' if secure else 'normally'})")
        self._load_entries()

    def _on_search_changed(self):
        """Handle search text change."""
        self.current_search = self.search_var.get()
        self._load_entries()

    def _on_filter_changed(self):
        """Handle filter change."""
        self.show_favorites_only = self.favorites_var.get()

        tag = self.tag_filter_var.get()
        self.current_tag_filter = tag if tag and tag != "All" else None

        self._load_entries()

    def _clear_filters(self):
        """Clear all filters."""
        self.search_var.set("")
        self.favorites_var.set(False)
        self.tag_filter_var.set("")
        self.current_search = ""
        self.current_tag_filter = None
        self.show_favorites_only = False
        self._load_entries()

    def _update_tag_filter_list(self):
        """Update the tag filter dropdown."""
        tags = self.db.get_all_tags()
        values = ["All"] + tags
        self.tag_filter_combo['values'] = values

        if not self.tag_filter_var.get() or self.tag_filter_var.get() not in values:
            self.tag_filter_var.set("All")

    def _show_statistics(self):
        """Show database statistics."""
        stats = self.db.get_statistics()

        msg = f"""Clipboard History Statistics

Total Entries: {stats['total_entries']}
  - Text Entries: {stats['text_entries']}
  - Image Entries: {stats['image_entries']}

Favorites: {stats['favorites']}
Pinned: {stats['pinned']}
Total Tags: {stats['total_tags']}
"""
        messagebox.showinfo("Statistics", msg)

    def _auto_refresh(self):
        """Auto-refresh entries periodically."""
        if self.root.winfo_exists():
            self._load_entries()
            self._update_tag_filter_list()
            self.root.after(2000, self._auto_refresh)

    def run(self):
        """Start the GUI main loop."""
        self.root.mainloop()

    def destroy(self):
        """Clean up and destroy the window."""
        self.root.destroy()


class TagDialog:
    """Dialog for managing tags on an entry."""

    def __init__(self, parent, db, entry_id):
        """Initialize tag dialog."""
        self.db = db
        self.entry_id = entry_id

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Manage Tags")
        self.dialog.geometry("400x300")
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self._create_widgets()
        self._load_tags()

    def _create_widgets(self):
        """Create dialog widgets."""
        # Current tags
        ttk.Label(self.dialog, text="Current Tags:", font=("Arial", 10, "bold")).pack(
            pady=(10, 5))

        # Listbox for tags
        self.tags_listbox = tk.Listbox(self.dialog, height=6)
        self.tags_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Buttons frame
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.pack(pady=10)

        ttk.Button(btn_frame, text="Add Tag", command=self._add_tag).pack(
            side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Remove Selected", command=self._remove_tag).pack(
            side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Close", command=self.dialog.destroy).pack(
            side=tk.LEFT, padx=5)

    def _load_tags(self):
        """Load current tags for the entry."""
        self.tags_listbox.delete(0, tk.END)

        tags = self.db.get_entry_tags(self.entry_id)
        for tag in tags:
            self.tags_listbox.insert(tk.END, tag)

    def _add_tag(self):
        """Add a new tag."""
        tag_name = simpledialog.askstring("Add Tag", "Enter tag name:",
                                          parent=self.dialog)

        if tag_name:
            tag_name = tag_name.strip().lower()
            if tag_name:
                self.db.add_tag(self.entry_id, tag_name)
                self._load_tags()

    def _remove_tag(self):
        """Remove selected tag."""
        selection = self.tags_listbox.curselection()
        if not selection:
            return

        tag_name = self.tags_listbox.get(selection[0])
        self.db.remove_tag(self.entry_id, tag_name)
        self._load_tags()
