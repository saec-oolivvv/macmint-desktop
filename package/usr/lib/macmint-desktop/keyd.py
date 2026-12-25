#!/usr/bin/python3
"""MacMint keyboard service.

Idle until the MacMint menu bar connects: the login screen, the consoles and other
desktops keep a normal keyboard. If the service stops, the kernel gives the keyboard
back at once. No key press is stored or sent: the session only receives action names.

Only the user sitting at the computer (active session on the local screen) is served.

Emergency: Ctrl + Alt + Shift + Esc gives the original keyboard back.
"""
import json
import os
import select
import socket
import struct
import sys
import time

import evdev
from evdev import ecodes as e

sys.path.insert(0, "/usr/lib/macmint-desktop")
import keymap  # noqa: E402

SOCKET = "/run/macmint/keys.sock"
NAME = "MacMint Keyboard"
SEAT = "/run/systemd/seats/seat0"


def active_user():
    """User of the session shown on the local screen, or None when logind does not say."""
    try:
        with open(SEAT) as f:
            return next((int(line.split("=", 1)[1]) for line in f if line.startswith("ACTIVE_UID=")), None)
    except (OSError, ValueError):
        return None


class Service:
    def __init__(self):
        self.devices = {}       # path -> keyboard in use
        self.ignored = set()
        self.pointers = {}      # path -> mouse built into the keyboard
        self.output = None
        self.client = None
        self.user = None
        self.buffer = b""
        self.ready = 0
        self.engine = keymap.Engine(self.emit, self.act)
        os.makedirs(os.path.dirname(SOCKET), exist_ok=True)
        if os.path.exists(SOCKET):
            os.remove(SOCKET)
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(SOCKET)
        os.chmod(SOCKET, 0o666)
        self.server.listen(4)

    # --------------------------------------------------------- devices
    def emit(self, code, value):
        self.output.write(e.EV_KEY, code, value)
        self.output.syn()

    def scan(self):
        for path in evdev.list_devices():
            if path in self.devices or path in self.ignored:
                continue
            try:
                device = evdev.InputDevice(path)
                caps = device.capabilities()
                keys = set(caps.get(e.EV_KEY, []))
                if device.info.bustype == e.BUS_VIRTUAL or not {e.KEY_A, e.KEY_Z, e.KEY_SPACE} <= keys:
                    self.ignored.add(path)
                    device.close()
                    continue
                if device.active_keys():
                    device.close()      # wait until every key is released
                    continue
                if e.EV_REL in caps:
                    buttons = [k for k in keys if 0x100 <= k < 0x160]
                    self.pointers[path] = evdev.UInput(
                        {e.EV_REL: caps[e.EV_REL], e.EV_KEY: buttons or [e.BTN_LEFT]},
                        name="MacMint Pointer", bustype=e.BUS_VIRTUAL)
                device.grab()
            except OSError as error:
                print("Ignored %s: %s" % (path, error), flush=True)
                self.ignored.add(path)
                self.send("busy")
                continue
            self.devices[path] = device
            print("In use: %s" % device.name, flush=True)

    def drop(self, path):
        device = self.devices.pop(path)
        try:
            device.ungrab()
        except OSError:
            pass
        device.close()
        if path in self.pointers:
            self.pointers.pop(path).close()

    def start(self):
        if self.output:
            return
        codes = [c for c in range(1, 0x2FF) if not 0x100 <= c < 0x160]
        self.output = evdev.UInput({e.EV_KEY: codes, e.EV_LED: [e.LED_NUML, e.LED_CAPSL, e.LED_SCROLLL]},
                                   name=NAME, vendor=0x4D4D, product=0x0001, bustype=e.BUS_VIRTUAL)
        self.ready = time.monotonic() + 1      # let X discover the virtual keyboard

    def stop(self):
        if self.output:
            self.engine.release_all()
        for path in list(self.devices):
            self.drop(path)
        self.ignored.clear()
        if self.output:
            self.output.close()
            self.output = None

    # ------------------------------------------------------------- session
    def act(self, name):
        self.send(name)

    def send(self, line):
        if self.client:
            try:
                self.client.send(line.encode() + b"\n", socket.MSG_DONTWAIT)
            except OSError:
                pass

    def accept(self):
        connection, _ = self.server.accept()
        _pid, uid, _gid = struct.unpack("3i", connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if uid < 1000 or self.client or active_user() not in (uid, None):
            connection.close()
            return
        self.client, self.user, self.buffer = connection, uid, b""

    def disconnect(self):
        self.stop()
        self.client.close()
        self.client = None

    def receive(self):
        try:
            data = self.client.recv(4096)
        except OSError:
            data = b""
        self.buffer += data
        if not data or len(self.buffer) > 65536:
            self.disconnect()
            return
        *lines, self.buffer = self.buffer.split(b"\n")
        for line in lines:
            try:
                message = json.loads(line)
                if message.get("mode") in keymap.MODES:
                    self.engine.mode = message["mode"]
                if isinstance(message.get("codes"), dict):
                    self.engine.codes = {str(k): int(v) for k, v in message["codes"].items() if 0 < int(v) < 256}
            except (ValueError, TypeError, AttributeError):
                continue
            self.start()

    # -------------------------------------------------------------- loop
    def read(self, path):
        try:
            events = list(self.devices[path].read())
        except OSError:
            self.drop(path)
            self.engine.release_all()
            return
        for event in events:
            if event.type == e.EV_KEY and not 0x100 <= event.code < 0x160:
                self.engine.key(event.code, event.value)
                held = self.engine.held
                if (event.code == e.KEY_ESC and event.value == 1 and held & keymap.CTRL
                        and held & keymap.ALT and held & keymap.SHIFT):
                    self.send("paused")
                    self.disconnect()
                    return
            elif path in self.pointers and event.type in (e.EV_REL, e.EV_KEY, e.EV_SYN):
                self.pointers[path].write_event(event)

    def leds(self):
        for event in self.output.read():
            if event.type == e.EV_LED:
                for device in self.devices.values():
                    try:
                        device.set_led(event.code, event.value)
                    except OSError:
                        pass

    def run(self):
        while True:
            fds = {self.server.fileno(): self.accept}
            if self.client:
                fds[self.client.fileno()] = self.receive
            if self.output:
                fds[self.output.fd] = self.leds
            for path, device in self.devices.items():
                fds[device.fd] = lambda p=path: self.read(p)
            ready, _, _ = select.select(fds, [], [], 1.0 if self.output else None)
            for fd in ready:
                fds[fd]()
                if fd == (self.client.fileno() if self.client else -1) or not self.output:
                    break       # things may have changed: rebuild the list
            if self.client and active_user() not in (self.user, None):
                self.disconnect()       # user switched: the keyboard belongs to the other session now
                continue
            if self.output and time.monotonic() >= self.ready:
                present = set(evdev.list_devices())
                self.ignored &= present
                self.scan()
                self.ready = time.monotonic() + 1


if __name__ == "__main__":
    Service().run()
