"""Signed updates: what must be installed, and above all what must not."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("update", os.path.join(HERE, "../package/usr/lib/macmint-desktop/update.py"))
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)
W = tempfile.mkdtemp()
sh = lambda *a: subprocess.run(a, check=True, capture_output=True)


def deb(version, name="macmint-desktop", arch="all"):
    root = os.path.join(W, "pkg")
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root + "/DEBIAN")
    with open(root + "/DEBIAN/control", "w") as f:
        f.write("Package: %s\nVersion: %s\nArchitecture: %s\nMaintainer: t <t@example.org>\nDescription: t\n" % (name, version, arch))
    out = os.path.join(W, "%s_%s_%s.deb" % (name, version, arch))
    sh("dpkg-deb", "--root-owner-group", "--build", root, out)
    return out


def sign(path, key):
    sh("openssl", "dgst", "-sha256", "-sign", key, "-out", path + ".sig", path)
    return path


def refused(code, *args):
    try:
        u.verify(*args)
    except u.Refused as error:
        assert str(error).startswith(code), (code, str(error))
        return
    raise AssertionError("accepted: %s" % (args,))


for name in ("good", "evil"):
    sh("openssl", "genrsa", "-out", W + "/%s.key" % name, "2048")
    sh("openssl", "rsa", "-in", W + "/%s.key" % name, "-pubout", "-out", W + "/%s.pem" % name)
good, evil, pub = W + "/good.key", W + "/evil.key", W + "/good.pem"
real_stat = os.stat
u.os = types.SimpleNamespace(**{k: getattr(os, k) for k in dir(os)})
u.os.stat = lambda p: types.SimpleNamespace(st_uid=0, st_mode=0o100644) if p == pub else real_stat(p)

ok = sign(deb("1.3.0"), good)
u.verify(ok, ok + ".sig", "1.3.0", "1.2.0", pub)
u.verify(ok, ok + ".sig", "1.3.0", "", pub)
refused("package not newer", ok, ok + ".sig", "1.3.0", "1.3.0", pub)
refused("package not newer", ok, ok + ".sig", "1.3.0", "1.10.0", pub)          # 1.10 is newer than 1.3
refused("package unexpected", ok, ok + ".sig", "1.4.0", "1.2.0", pub)           # tag and package disagree
bad = sign(deb("1.3.1"), evil)
refused("signature", bad, bad + ".sig", "1.3.1", "1.2.0", pub)
with open(ok, "ab") as f:
    f.write(b"x")
refused("signature", ok, ok + ".sig", "1.3.0", "1.2.0", pub)
other = sign(deb("9.0.0", name="mintmail"), good)                               # signed by SAEC, but not MacMint
refused("package unexpected", other, other + ".sig", "9.0.0", "1.2.0", pub)
u.os.stat = lambda p: types.SimpleNamespace(st_uid=1000, st_mode=0o100644) if p == pub else real_stat(p)
refused("key", ok, ok + ".sig", "1.3.0", "1.2.0", pub)

for url, expected in (("https://github.com/x", True), ("https://objects.githubusercontent.com/x", True), ("http://github.com/x", False),
                      ("https://github.com.evil.org/x", False), ("https://evilgithub.com/x", False), ("https://a@github.com/x", False), ("file:///etc/passwd", False)):
    assert u.allowed(url) is expected, url

# whole run with a fake GitHub: order, state file, nothing installed when refused
calls, state = [], os.path.join(W, "state")
u.STATE, u.installed, u.latest, u.healthy = state, lambda: "1.2.0", lambda: "1.2.0", lambda: True
u.apt = lambda path, *o: calls.append((os.path.basename(path), o)) or types.SimpleNamespace(returncode=0, stderr="", stdout="")
assert u.update() == ("current", "1.2.0") and not calls
u.latest, u.download, u.verify = lambda: "1.3.0", lambda url, path, limit: open(path, "wb").close(), lambda *a: None
assert u.update() == ("updated", "1.3.0") and calls == [("macmint-desktop_1.3.0_all.deb", ())] and os.path.exists(state + "/previous.deb")


def no(*_a):
    raise u.Refused("signature does not match")


calls.clear()
u.verify = no
try:
    u.update()
    raise AssertionError("installed without a valid signature")
except u.Refused:
    assert not calls
u.verify, u.healthy = lambda *a: None, lambda: False
try:
    u.update()
    raise AssertionError("broken version kept")
except u.Refused as error:
    assert str(error).startswith("install") and calls[-1] == ("previous.deb", ("--allow-downgrades",))
shutil.rmtree(W)
print("ok update")
sys.exit(0)
