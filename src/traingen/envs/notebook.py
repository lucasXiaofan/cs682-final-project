from copy import deepcopy


class NotebookAPI:
    _DOC_OWNER = "NotebookAPI, a note-taking app with notebooks, folders and notes; one notebook is open at a time."

    def __init__(self):
        self.notebooks = {}          # {notebook: {folder: {title: {"body": str, "tags": [..], "pinned": bool}}}}
        self.open_book = None

    def _load_scenario(self, config, long_context=False):
        self.notebooks = deepcopy(config.get("notebooks", {"personal": {"inbox": {}}}))
        for nb in self.notebooks.values():
            for folder in nb.values():
                for note in folder.values():
                    note.setdefault("tags", []); note.setdefault("pinned", False); note.setdefault("body", "")
        self.open_book = config.get("open_book")

    def _book(self):
        if self.open_book is None: return None, {"error": "No notebook is open. Call open_notebook first."}
        return self.notebooks[self.open_book], None

    def _note(self, folder, title):
        book, err = self._book()
        if err: return None, err
        if folder not in book: return None, {"error": f"Folder '{folder}' does not exist in notebook '{self.open_book}'."}
        if title not in book[folder]: return None, {"error": f"No note titled '{title}' in folder '{folder}'."}
        return book[folder][title], None

    def show_notebooks(self) -> dict:
        """List all notebooks and which one is open.

        Returns:
            notebooks (list): Names of all notebooks.
            open_book (str): The notebook currently open, or null.
        """
        return {"notebooks": sorted(self.notebooks), "open_book": self.open_book}

    def open_notebook(self, name: str) -> dict:
        """Open a notebook so that folder and note tools act on it.

        Args:
            name (str): Name of the notebook to open.

        Returns:
            open_book (str): The notebook now open.
        """
        if name not in self.notebooks: return {"error": f"Notebook '{name}' not found. Available: {sorted(self.notebooks)}"}
        self.open_book = name
        return {"open_book": name}

    def show_folders(self) -> dict:
        """List the folders of the open notebook with the number of notes in each.

        Returns:
            folders (dict): Folder name -> number of notes.
        """
        book, err = self._book()
        return err or {"folders": {f: len(n) for f, n in sorted(book.items())}}

    def add_folder(self, folder: str) -> dict:
        """Create an empty folder in the open notebook.

        Args:
            folder (str): Name of the new folder.

        Returns:
            created (str): Name of the created folder.
        """
        book, err = self._book()
        if err: return err
        if folder in book: return {"error": f"Folder '{folder}' already exists."}
        book[folder] = {}
        return {"created": folder}

    def note_titles(self, folder: str) -> dict:
        """List the note titles in a folder of the open notebook (pinned notes first).

        Args:
            folder (str): Folder to list.

        Returns:
            titles (list): Note titles.
        """
        book, err = self._book()
        if err: return err
        if folder not in book: return {"error": f"Folder '{folder}' does not exist in notebook '{self.open_book}'."}
        notes = book[folder]
        return {"titles": sorted(notes, key=lambda t: (not notes[t]["pinned"], t))}

    def view_note(self, folder: str, title: str) -> dict:
        """Show the body, tags and pin status of a note.

        Args:
            folder (str): Folder holding the note.
            title (str): Exact note title.

        Returns:
            body (str): Note text.
            tags (list): Tags on the note.
            pinned (bool): Whether the note is pinned.
        """
        note, err = self._note(folder, title)
        return err or {"body": note["body"], "tags": list(note["tags"]), "pinned": note["pinned"]}

    def compose_note(self, folder: str, title: str, body: str = "") -> dict:
        """Create a new note in a folder of the open notebook.

        Args:
            folder (str): Folder for the note.
            title (str): Title of the new note; must be unique in the folder.
            body (str): Initial text. Defaults to empty.

        Returns:
            created (str): Title of the created note.
        """
        book, err = self._book()
        if err: return err
        if folder not in book: return {"error": f"Folder '{folder}' does not exist in notebook '{self.open_book}'."}
        if title in book[folder]: return {"error": f"A note titled '{title}' already exists in '{folder}'."}
        book[folder][title] = {"body": body, "tags": [], "pinned": False}
        return {"created": title}

    def extend_note(self, folder: str, title: str, text: str) -> dict:
        """Append a new line of text to the end of a note.

        Args:
            folder (str): Folder holding the note.
            title (str): Exact note title.
            text (str): Text to append as a new line.

        Returns:
            body (str): The updated note text.
        """
        note, err = self._note(folder, title)
        if err: return err
        note["body"] = (note["body"] + "\n" + text) if note["body"] else text
        return {"body": note["body"]}

    def relocate_note(self, title: str, from_folder: str, to_folder: str) -> dict:
        """Move a note to another folder of the open notebook.

        Args:
            title (str): Exact note title.
            from_folder (str): Folder the note is in now.
            to_folder (str): Destination folder (must exist).

        Returns:
            moved (str): Description of the move.
        """
        note, err = self._note(from_folder, title)
        if err: return err
        book = self.notebooks[self.open_book]
        if to_folder not in book: return {"error": f"Folder '{to_folder}' does not exist in notebook '{self.open_book}'."}
        if title in book[to_folder]: return {"error": f"'{to_folder}' already has a note titled '{title}'."}
        book[to_folder][title] = book[from_folder].pop(title)
        return {"moved": f"{title}: {from_folder} -> {to_folder}"}

    def retitle_note(self, folder: str, title: str, new_title: str) -> dict:
        """Give a note a new title.

        Args:
            folder (str): Folder holding the note.
            title (str): Current title.
            new_title (str): New title.

        Returns:
            title (str): The new title.
        """
        note, err = self._note(folder, title)
        if err: return err
        book = self.notebooks[self.open_book]
        if new_title in book[folder]: return {"error": f"A note titled '{new_title}' already exists in '{folder}'."}
        book[folder][new_title] = book[folder].pop(title)
        return {"title": new_title}

    def label_note(self, folder: str, title: str, tag: str) -> dict:
        """Add a tag to a note (tags are lowercase; duplicates are ignored).

        Args:
            folder (str): Folder holding the note.
            title (str): Exact note title.
            tag (str): Tag to add.

        Returns:
            tags (list): Tags on the note after the change.
        """
        note, err = self._note(folder, title)
        if err: return err
        t = tag.lower().strip()
        if t not in note["tags"]: note["tags"].append(t)
        return {"tags": list(note["tags"])}

    def toggle_pin(self, folder: str, title: str) -> dict:
        """Pin an unpinned note or unpin a pinned one.

        Args:
            folder (str): Folder holding the note.
            title (str): Exact note title.

        Returns:
            pinned (bool): Pin status after the change.
        """
        note, err = self._note(folder, title)
        if err: return err
        note["pinned"] = not note["pinned"]
        return {"pinned": note["pinned"]}

    def keyword_lookup(self, keyword: str) -> dict:
        """Find notes in the open notebook whose title or body contains a keyword (case-insensitive).

        Args:
            keyword (str): Word or phrase to look for.

        Returns:
            matches (list): Entries 'folder/title' of matching notes.
        """
        book, err = self._book()
        if err: return err
        k = keyword.lower()
        return {"matches": [f"{f}/{t}" for f, notes in sorted(book.items()) for t, n in sorted(notes.items())
                            if k in t.lower() or k in n["body"].lower()]}

    def word_total(self, folder: str, title: str) -> dict:
        """Count the words in a note's body.

        Args:
            folder (str): Folder holding the note.
            title (str): Exact note title.

        Returns:
            words (int): Number of words.
        """
        note, err = self._note(folder, title)
        return err or {"words": len(note["body"].split())}

    def trash_note(self, folder: str, title: str) -> dict:
        """Delete a note permanently.

        Args:
            folder (str): Folder holding the note.
            title (str): Exact note title.

        Returns:
            deleted (str): Title of the deleted note.
        """
        note, err = self._note(folder, title)
        if err: return err
        del self.notebooks[self.open_book][folder][title]
        return {"deleted": title}
