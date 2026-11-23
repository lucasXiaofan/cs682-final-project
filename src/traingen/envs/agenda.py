from copy import deepcopy


def _m(hhmm):
    h, m = str(hhmm).split(":"); return int(h) * 60 + int(m)


def _hm(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


class AgendaAPI:
    _DOC_OWNER = "AgendaAPI, a personal calendar; dates are YYYY-MM-DD and times are 24h HH:MM."

    def __init__(self):
        self.events = {}             # {event_id: {title, date, start, end, location, attendees, reminder_min}}
        self.owner = ""
        self._next = 1

    def _load_scenario(self, config, long_context=False):
        self.events = deepcopy(config.get("events", {}))
        for ev in self.events.values():
            ev.setdefault("location", ""); ev.setdefault("attendees", []); ev.setdefault("reminder_min", None)
        self.owner = config.get("owner", "me")
        nums = [int(k[2:]) for k in self.events if k.startswith("ev") and k[2:].isdigit()]
        self._next = max(nums, default=0) + 1

    def _get(self, event_id):
        if event_id not in self.events: return None, {"error": f"No event with id '{event_id}'."}
        return self.events[event_id], None

    def _clash(self, date, start, end, skip=None):
        for i, e in self.events.items():
            if i != skip and e["date"] == date and _m(start) < _m(e["end"]) and _m(e["start"]) < _m(end): return i
        return None

    def day_agenda(self, date: str) -> dict:
        """List the events on one date, sorted by start time.

        Args:
            date (str): Date as YYYY-MM-DD.

        Returns:
            events (list): Items 'event_id | start-end | title'.
        """
        evs = sorted(((e["start"], i) for i, e in self.events.items() if e["date"] == date))
        return {"events": [f"{i} | {self.events[i]['start']}-{self.events[i]['end']} | {self.events[i]['title']}" for _, i in evs]}

    def event_info(self, event_id: str) -> dict:
        """Show all fields of one event.

        Args:
            event_id (str): Event id such as 'ev3'.

        Returns:
            event (dict): Title, date, start, end, location, attendees, reminder_min.
        """
        ev, err = self._get(event_id)
        return err or {"event": deepcopy(ev)}

    def schedule_event(self, title: str, date: str, start: str, end: str, location: str = "") -> dict:
        """Create an event. Fails if it overlaps another event on the same date.

        Args:
            title (str): Event title.
            date (str): Date as YYYY-MM-DD.
            start (str): Start time HH:MM.
            end (str): End time HH:MM, after start.
            location (str): Optional place. Defaults to empty.

        Returns:
            event_id (str): Id of the new event.
        """
        if _m(end) <= _m(start): return {"error": "End time must be after start time."}
        c = self._clash(date, start, end)
        if c: return {"error": f"Overlaps with {c} ('{self.events[c]['title']}')."}
        eid = f"ev{self._next}"; self._next += 1
        self.events[eid] = {"title": title, "date": date, "start": start, "end": end, "location": location, "attendees": [], "reminder_min": None}
        return {"event_id": eid}

    def shift_event(self, event_id: str, date: str, start: str, end: str) -> dict:
        """Move an event to a new date and time. Fails on overlap.

        Args:
            event_id (str): Event id.
            date (str): New date YYYY-MM-DD.
            start (str): New start HH:MM.
            end (str): New end HH:MM.

        Returns:
            event_id (str): Id of the moved event.
            date (str): New date.
            start (str): New start time.
        """
        ev, err = self._get(event_id)
        if err: return err
        if _m(end) <= _m(start): return {"error": "End time must be after start time."}
        c = self._clash(date, start, end, skip=event_id)
        if c: return {"error": f"Overlaps with {c} ('{self.events[c]['title']}')."}
        ev.update(date=date, start=start, end=end)
        return {"event_id": event_id, "date": date, "start": start}

    def drop_event(self, event_id: str) -> dict:
        """Cancel (delete) an event.

        Args:
            event_id (str): Event id.

        Returns:
            cancelled (str): Title of the cancelled event.
        """
        ev, err = self._get(event_id)
        if err: return err
        del self.events[event_id]
        return {"cancelled": ev["title"]}

    def invite_guest(self, event_id: str, guest: str) -> dict:
        """Add a guest (name or email) to an event.

        Args:
            event_id (str): Event id.
            guest (str): Guest name or email.

        Returns:
            attendees (list): Guests after the change.
        """
        ev, err = self._get(event_id)
        if err: return err
        if guest in ev["attendees"]: return {"error": f"{guest} is already invited."}
        ev["attendees"].append(guest)
        return {"attendees": list(ev["attendees"])}

    def uninvite_guest(self, event_id: str, guest: str) -> dict:
        """Remove a guest from an event.

        Args:
            event_id (str): Event id.
            guest (str): Guest exactly as listed.

        Returns:
            attendees (list): Guests after the change.
        """
        ev, err = self._get(event_id)
        if err: return err
        if guest not in ev["attendees"]: return {"error": f"{guest} is not on the guest list {ev['attendees']}."}
        ev["attendees"].remove(guest)
        return {"attendees": list(ev["attendees"])}

    def set_alert(self, event_id: str, minutes_before: int) -> dict:
        """Set a reminder some minutes before an event starts.

        Args:
            event_id (str): Event id.
            minutes_before (int): Minutes before the start, 0-1440.

        Returns:
            reminder_min (int): Reminder after the change.
        """
        ev, err = self._get(event_id)
        if err: return err
        if not 0 <= int(minutes_before) <= 1440: return {"error": "minutes_before must be between 0 and 1440."}
        ev["reminder_min"] = int(minutes_before)
        return {"reminder_min": ev["reminder_min"]}

    def first_free_gap(self, date: str, duration_min: int, earliest: str = "09:00", latest: str = "18:00") -> dict:
        """Find the earliest free gap of a given length on a date.

        Args:
            date (str): Date YYYY-MM-DD.
            duration_min (int): Length of the gap in minutes.
            earliest (str): Do not start before this time. Defaults to 09:00.
            latest (str): Must end by this time. Defaults to 18:00.

        Returns:
            start (str): Start of the gap HH:MM.
            end (str): End of the gap HH:MM.
        """
        t = _m(earliest); stop = _m(latest); d = int(duration_min)
        busy = sorted((_m(e["start"]), _m(e["end"])) for e in self.events.values() if e["date"] == date)
        for s, e in busy:
            if t + d <= s: break
            t = max(t, e)
        if t + d > stop: return {"error": f"No free gap of {d} minutes on {date} between {earliest} and {latest}."}
        return {"start": _hm(t), "end": _hm(t + d)}

    def find_events(self, keyword: str) -> dict:
        """Search event titles and locations for a keyword (case-insensitive).

        Args:
            keyword (str): Text to search for.

        Returns:
            matches (list): Items 'event_id | date start | title'.
        """
        k = keyword.lower()
        hits = sorted((e["date"], e["start"], i) for i, e in self.events.items() if k in e["title"].lower() or k in e["location"].lower())
        return {"matches": [f"{i} | {d} {s} | {self.events[i]['title']}" for d, s, i in hits]}
