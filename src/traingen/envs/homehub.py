from copy import deepcopy


class HomeHubAPI:
    _DOC_OWNER = "HomeHubAPI, a smart-home hub controlling lights, thermostats, plugs and door locks by device id."

    def __init__(self):
        self.devices = {}            # {device_id: {kind, room, name, on, level, target_c, locked}}
        self.routines = {}           # {name: {"time": HH:MM, "device_id": str, "action": "on"|"off"}}
        self.away_mode = False

    def _load_scenario(self, config, long_context=False):
        self.devices = deepcopy(config.get("devices", {}))
        self.routines = deepcopy(config.get("routines", {}))
        self.away_mode = bool(config.get("away_mode", False))

    def _dev(self, device_id, kinds=None):
        d = self.devices.get(device_id)
        if d is None: return None, {"error": f"No device '{device_id}'."}
        if kinds and d["kind"] not in kinds: return None, {"error": f"{device_id} is a {d['kind']}, not a {' or '.join(kinds)}."}
        return d, None

    def room_list(self) -> dict:
        """List rooms with the number of devices in each.

        Returns:
            rooms (dict): Room -> device count.
        """
        rooms = {}
        for d in self.devices.values(): rooms[d["room"]] = rooms.get(d["room"], 0) + 1
        return {"rooms": dict(sorted(rooms.items()))}

    def room_devices(self, room: str) -> dict:
        """List the devices in a room.

        Args:
            room (str): Room name, e.g. 'kitchen'.

        Returns:
            devices (list): Items 'device_id | kind | name'.
        """
        rows = [f"{i} | {d['kind']} | {d['name']}" for i, d in sorted(self.devices.items()) if d["room"].lower() == room.lower()]
        if not rows: return {"error": f"No devices in room '{room}'."}
        return {"devices": rows}

    def device_status(self, device_id: str) -> dict:
        """Show the current state of one device.

        Args:
            device_id (str): Device id.

        Returns:
            device (dict): All fields of the device.
        """
        d, err = self._dev(device_id)
        return err or {"device": deepcopy(d)}

    def switch_device(self, device_id: str, on: bool) -> dict:
        """Turn a light, plug or thermostat on or off.

        Args:
            device_id (str): Device id.
            on (bool): True to turn on, False to turn off.

        Returns:
            on (bool): Power state after the change.
        """
        d, err = self._dev(device_id, ["light", "plug", "thermostat"])
        if err: return err
        d["on"] = bool(on)
        return {"on": d["on"]}

    def dim(self, device_id: str, level: int) -> dict:
        """Set a light's brightness in percent (1-100); also turns it on.

        Args:
            device_id (str): Light id.
            level (int): Brightness 1-100.

        Returns:
            level (int): Brightness after the change.
        """
        d, err = self._dev(device_id, ["light"])
        if err: return err
        if not 1 <= int(level) <= 100: return {"error": "level must be between 1 and 100."}
        d["level"] = int(level); d["on"] = True
        return {"level": d["level"]}

    def heat_to(self, device_id: str, celsius: float) -> dict:
        """Set a thermostat's target temperature (10-30 C); also turns it on.

        Args:
            device_id (str): Thermostat id.
            celsius (float): Target in degrees Celsius.

        Returns:
            target_c (float): Target after the change.
        """
        d, err = self._dev(device_id, ["thermostat"])
        if err: return err
        if not 10 <= float(celsius) <= 30: return {"error": "celsius must be between 10 and 30."}
        d["target_c"] = float(celsius); d["on"] = True
        return {"target_c": d["target_c"]}

    def bolt(self, device_id: str, locked: bool) -> dict:
        """Lock or unlock a door lock.

        Args:
            device_id (str): Lock id.
            locked (bool): True to lock, False to unlock.

        Returns:
            locked (bool): Lock state after the change.
        """
        d, err = self._dev(device_id, ["lock"])
        if err: return err
        d["locked"] = bool(locked)
        return {"locked": d["locked"]}

    def add_routine(self, name: str, time: str, device_id: str, action: str) -> dict:
        """Create a daily routine that switches a device on or off at a time.

        Args:
            name (str): Unique routine name.
            time (str): Daily time HH:MM.
            device_id (str): Device to switch.
            action (str): 'on' or 'off'.

        Returns:
            routine (str): The created routine name.
        """
        if name in self.routines: return {"error": f"A routine named '{name}' already exists."}
        d, err = self._dev(device_id, ["light", "plug", "thermostat"])
        if err: return err
        if action not in ("on", "off"): return {"error": "action must be 'on' or 'off'."}
        self.routines[name] = {"time": time, "device_id": device_id, "action": action}
        return {"routine": name}

    def delete_routine(self, name: str) -> dict:
        """Delete a routine.

        Args:
            name (str): Routine name.

        Returns:
            deleted (str): Name of the deleted routine.
        """
        if name not in self.routines: return {"error": f"No routine '{name}'. Routines: {sorted(self.routines)}"}
        del self.routines[name]
        return {"deleted": name}

    def routine_list(self) -> dict:
        """List all routines.

        Returns:
            routines (dict): Name -> time, device_id, action.
        """
        return {"routines": deepcopy(self.routines)}

    def away(self, enabled: bool) -> dict:
        """Turn away mode on or off. Turning it on also switches every light off and locks every lock.

        Args:
            enabled (bool): True to enable away mode.

        Returns:
            away_mode (bool): Away mode after the change.
        """
        self.away_mode = bool(enabled)
        if self.away_mode:
            for d in self.devices.values():
                if d["kind"] == "light": d["on"] = False
                if d["kind"] == "lock": d["locked"] = True
        return {"away_mode": self.away_mode}

    def energy_today(self, room: str) -> dict:
        """Estimated energy use today for the devices that are on in a room (lights 0.06 kWh per 10% level, plugs 1.2, thermostats 3.5).

        Args:
            room (str): Room name.

        Returns:
            kwh (float): Estimated kWh.
        """
        tot = 0.0; found = False
        for d in self.devices.values():
            if d["room"].lower() != room.lower(): continue
            found = True
            if not d.get("on"): continue
            tot += {"light": 0.06 * d.get("level", 100) / 10, "plug": 1.2, "thermostat": 3.5}.get(d["kind"], 0)
        if not found: return {"error": f"No devices in room '{room}'."}
        return {"kwh": round(tot, 2)}
