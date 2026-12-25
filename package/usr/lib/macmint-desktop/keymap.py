"""Règles de clavier façon macOS. Aucune entrée/sortie ici : tout est testable.

Les codes sont ceux du noyau (positions physiques). Les lettres qui portent une
action (Q, H, M…) sont fournies par la session, d'après la disposition active,
pour fonctionner en AZERTY comme en QWERTY.
"""
ESC, BACKSPACE, TAB, ENTER, LEFTCTRL, GRAVE, LEFTSHIFT = 1, 14, 15, 28, 29, 41, 42
RIGHTSHIFT, LEFTALT, SPACE, RIGHTCTRL, HOME, UP, LEFT = 54, 56, 57, 97, 102, 103, 105
RIGHT, END, DOWN, DELETE, SCALE, LEFTMETA, RIGHTMETA, DASHBOARD = 106, 107, 108, 111, 120, 125, 126, 204
F4 = 62
CMD, CTRL, SHIFT, ALT = {LEFTMETA, RIGHTMETA}, {LEFTCTRL, RIGHTCTRL}, {LEFTSHIFT, RIGHTSHIFT}, {LEFTALT}
MODIFIERS = CMD | CTRL | SHIFT | ALT
LETTERS = set(range(16, 26)) | set(range(30, 41)) - {40} | set(range(44, 51)) | {39}
DIGITS = set(range(2, 11))
MODES = {"app", "terminal", "files", "browser", "raw"}
SCREENSHOTS = {4: "shot-screen", 5: "shot-area", 6: "shot-options"}


class Engine:
    def __init__(self, emit, act):
        self._emit = emit       # emit(code, valeur)
        self._act = act         # act(nom)
        self.mode = "app"
        self.codes = {}
        self.reset()

    def reset(self):
        self.held = set()       # modificateurs physiques enfoncés
        self.out = set()        # modificateurs émis
        self.keys = {}          # touche physique -> None (transmise) ou accords à répéter
        self.switching = False

    def release_all(self):
        for code, chords in self.keys.items():
            if chords is None:
                self._emit(code, 0)
        for code in self.out:
            self._emit(code, 0)
        self.reset()

    def key(self, code, value):
        if code in MODIFIERS:
            if value != 2:
                (self.held.add if value else self.held.discard)(code)
                if self.switching and not self.held & CMD:
                    self.switching = False
                self._sync(self._base())
            return
        if value == 1:
            result = self._resolve(code)
            if result is None:
                self.keys[code] = None
                self._emit(code, 1)
            else:
                self.keys[code] = [] if isinstance(result, str) else result
                if isinstance(result, str):
                    self._act(result)
                else:
                    self._chords(result)
        elif code not in self.keys:
            self._emit(code, value)         # enfoncée avant la prise en main
        elif value == 0:
            if self.keys.pop(code) is None:
                self._emit(code, 0)
        elif self.keys[code] is None:
            self._emit(code, 2)
        else:
            self._chords(self.keys[code])

    # ------------------------------------------------------------------
    def _base(self):
        base = self.held & (CTRL | SHIFT | ALT)
        if self.held & CMD:
            if self.mode == "raw":
                base |= self.held & CMD
            else:
                base.add(LEFTALT if self.switching else LEFTCTRL)
        return base

    def _sync(self, wanted):
        # Ajouter avant de retirer : évite un « Alt seul » qui ouvrirait un menu
        for code in sorted(wanted - self.out):
            self._emit(code, 1)
        for code in sorted(self.out - wanted):
            self._emit(code, 0)
        self.out = set(wanted)

    def _chords(self, chords):
        for modifiers, code in chords:
            self._sync(modifiers)
            self._emit(code, 1)
            self._emit(code, 0)
        self._sync(self._base())

    def _is(self, code, name):
        return self.codes.get(name) == code

    def _resolve(self, code):
        if self.mode == "raw":
            return None
        if code == SCALE:
            return "expo"
        if code == DASHBOARD:
            return "launchpad"
        cmd, opt = self.held & CMD, self.held & ALT
        ctrl, shift = self.held & CTRL, self.held & SHIFT
        if cmd:
            return self._command(code, opt, ctrl, shift)
        if opt and not ctrl:
            if code in (LEFT, RIGHT, DELETE) or (code == BACKSPACE and self.mode != "terminal"):
                return [({LEFTCTRL} | shift, code)]
        elif ctrl and not opt and not shift:
            return {LEFT: "space-left", RIGHT: "space-right", UP: "expo", DOWN: "scale"}.get(code)
        return None

    def _command(self, code, opt, ctrl, shift):
        if code == TAB:
            self.switching = True
            self._sync(self._base())
            return None
        if self.switching:
            return None
        if code == GRAVE:
            return [({LEFTALT} | shift, GRAVE)]
        if code == SPACE and not opt and not ctrl:
            return "spotlight"
        if code == ESC and opt:
            return "force-quit"
        if self._is(code, "q"):
            return "lock" if ctrl else "logout" if shift else "quit"
        if self._is(code, "h"):
            return "hide-others" if opt else "hide"
        if self._is(code, "m") and not shift:
            return "minimize"
        if self._is(code, "f") and ctrl:
            return "fullscreen"
        if shift and code in SCREENSHOTS:
            return SCREENSHOTS[code]
        if self.mode == "files":
            if code == UP:
                return [({LEFTALT}, UP)]
            if code == DOWN:
                return [(set(), ENTER)]
            if code == BACKSPACE:
                return [(set(), DELETE)]
            if self._is(code, "i"):
                return [({LEFTALT}, ENTER)]
            if self._is(code, "period") and shift and "h" in self.codes:
                return [({LEFTCTRL}, self.codes["h"])]
        if code in (LEFT, RIGHT):
            return [(set(shift), HOME if code == LEFT else END)]
        if code in (UP, DOWN):
            return [({LEFTCTRL} | shift, HOME if code == UP else END)]
        if self.mode == "terminal":
            if code == BACKSPACE and "u" in self.codes:
                return [({LEFTCTRL}, self.codes["u"])]
            if code in LETTERS:
                return [({LEFTCTRL, LEFTSHIFT}, code)]
            if code in DIGITS:
                return [({LEFTALT}, code)]
        if code == BACKSPACE:
            return [({LEFTSHIFT}, HOME), (set(), BACKSPACE)]
        if self.mode == "browser" and opt and code in LETTERS:
            return [({LEFTCTRL, LEFTSHIFT}, code)]
        return None
