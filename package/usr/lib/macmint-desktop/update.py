#!/usr/bin/python3 -I
"""Signed updates for MacMint. Runs as root, once a day (macmint-update.timer) or on request.

Nothing downloaded is trusted until its RSA signature matches the public key installed
with the package. Then the package must be macmint-desktop, and strictly newer than the
installed version: neither GitHub nor the network can push something else, or an old
vulnerable release. No data about you or this computer is sent.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = "https://github.com/saec-oolivvv/macmint-desktop"
PACKAGE = "macmint-desktop"
PUBKEY = "/usr/share/macmint-desktop/update-pubkey.pem"
STATE = "/var/lib/macmint"
HOSTS = ("github.com", "githubusercontent.com")
MAX_DEB, MAX_SIG = 150_000_000, 8192
ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C.UTF-8", "DEBIAN_FRONTEND": "noninteractive"}
TIMER = "macmint-update.timer"


class Refused(Exception):
    """The update is not installed. The first word is a stable code, shown in the settings window."""


def allowed(url):
    parts = urllib.parse.urlparse(url)
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and not parts.username and any(host == h or host.endswith("." + h) for h in HOSTS)


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise Refused("network redirection refused")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and req.get_method() == "HEAD":
            new.method = "HEAD"
        return new


def request(url, method="GET"):
    if not allowed(url):
        raise Refused("network address refused")
    try:
        return urllib.request.build_opener(SafeRedirect()).open(
            urllib.request.Request(url, headers={"User-Agent": PACKAGE}, method=method), timeout=30)
    except urllib.error.HTTPError as error:
        raise Refused("network HTTP %s" % error.code)
    except (urllib.error.URLError, OSError) as error:
        raise Refused("network %s" % getattr(error, "reason", error))


def latest():
    """Latest published version, or None. Uses the public page: the API allows 60 calls per hour for a whole household."""
    with request(REPO + "/releases/latest", "HEAD") as answer:
        found = re.search(r"/releases/tag/v(\d+\.\d+\.\d+)$", answer.geturl())
    return found.group(1) if found else None


def download(url, path, limit):
    total = 0
    with request(url) as answer, open(path, "wb") as out:
        while True:
            chunk = answer.read(1 << 18)
            if not chunk:
                return
            total += len(chunk)
            if total > limit:
                raise Refused("package too large")
            out.write(chunk)


def run(*argv, timeout=120):
    return subprocess.run(argv, capture_output=True, text=True, env=ENV, timeout=timeout, cwd="/")


def installed():
    result = run("dpkg-query", "-W", "-f=${Version}", PACKAGE)
    return result.stdout.strip() if result.returncode == 0 else ""


def newer(candidate, current):
    return not current or run("dpkg", "--compare-versions", candidate, "gt", current).returncode == 0


def verify(deb, sig, version, current, pubkey=PUBKEY):
    """Signature first: an unsigned file is never even parsed."""
    info = os.stat(pubkey)
    if info.st_uid != 0 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise Refused("key public key is not protected")
    result = run("openssl", "dgst", "-sha256", "-verify", pubkey, "-signature", sig, deb)
    if result.returncode != 0 or "Verified OK" not in result.stdout:
        raise Refused("signature does not match")
    name, arch, found = (run("dpkg-deb", "--field", deb, field).stdout.strip()
                         for field in ("Package", "Architecture", "Version"))
    if name != PACKAGE or arch != "all" or found != version:
        raise Refused("package unexpected: %s %s %s" % (name[:40], arch[:10], found[:20]))
    if not newer(found, current):
        raise Refused("package not newer")


def healthy():
    return run("python3", "-I", "-c", "import sys; sys.path.insert(0, '/usr/lib/macmint-desktop'); "
               "import keymap, i18n, update").returncode == 0


def apt(deb, *options):
    return run("apt-get", "install", "-y", "-o", "DPkg::Lock::Timeout=300", "-o", "Dpkg::Options::=--force-confold",
               *options, deb, timeout=1800)


def write_state(**values):
    os.makedirs(STATE, exist_ok=True)
    temporary = os.path.join(STATE, "update.json.tmp")
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(dict(values, checked=int(time.time())), f)
    os.chmod(temporary, 0o644)
    os.replace(temporary, os.path.join(STATE, "update.json"))


def update():
    current = installed()
    version = latest()
    if not version or not newer(version, current):
        write_state(state="current", version=current)
        return "current", current
    work = tempfile.mkdtemp(prefix="macmint-update-")
    try:
        name = "%s_%s_all.deb" % (PACKAGE, version)
        deb = os.path.join(work, name)
        base = "%s/releases/download/v%s/%s" % (REPO, version, name)
        download(base + ".sig", deb + ".sig", MAX_SIG)
        download(base, deb, MAX_DEB)
        verify(deb, deb + ".sig", version, current)
        os.chmod(work, 0o755)           # apt reads the file as user _apt
        os.chmod(deb, 0o644)
        result = apt(deb)
        if result.returncode != 0:
            raise Refused("install " + " ".join((result.stderr or result.stdout).split())[-200:])
        previous = os.path.join(STATE, "previous.deb")
        if not healthy():
            if os.path.exists(previous):
                apt(previous, "--allow-downgrades")
            raise Refused("install new version does not start, previous one restored")
        os.makedirs(STATE, exist_ok=True)
        shutil.copyfile(deb, previous)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    write_state(state="updated", version=version, previous=current)
    return "updated", version


def main(argv):
    action = argv[0] if argv else "now"
    if os.geteuid() != 0 or action not in ("now", "on", "off") or len(argv) > 1:
        print("usage (root): update.py [now|on|off]", file=sys.stderr)
        return 2
    if action != "now":
        return subprocess.run(["systemctl", "enable" if action == "on" else "disable", "--now", TIMER], env=ENV).returncode
    try:
        print("%s %s" % update())
        return 0
    except Refused as error:
        write_state(state="failed", version=installed(), error=str(error)[:240])
        print("failed %s" % error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
