"""Rastert Prisms Icons, färbt sie rot und packt alles nach src/assets_data.blood.

Aufruf (aus dem Projektordner):  python -I tools/assets.py
Braucht nur Python und Microsoft Edge.
"""
import colorsys
import pathlib
import struct
import subprocess
import tempfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = ROOT / "art" / "prism"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# Oberflächen-Symbole: Name -> Datei. Größen 16 (Menüs, Seitenleiste) und 24 (Werkzeugleiste).
ACTIONS = {
    n: n + ".svg"
    for n in (
        "new viewfolder settings help checkupdate news launch status-bad tag export copy delete "
        "shortcut bug about refresh log minecraft loadermods resourcepacks shaderpacks worlds "
        "screenshots server notes accounts appearance java instance-settings custom-commands "
        "centralmods launcher"
    ).split()
}
ACTIONS.update({"cat": "cat.png", "noaccount": "noaccount.png", "modrinth": "i_modrinth.svg"})

# Instanz-Symbole: 48 im Raster, 80 in der Seitenleiste.
INSTANCE = (
    "grass stone dirt gold iron diamond planks brick tnt creeper squarecreeper enderman enderpearl "
    "netherstar meat magitech chicken bee fox skeleton steve herobrine gear flame fabricmc quiltmc "
    "neoforged modrinth ftb_logo"
).split()

CAT_W, CAT_H = 399, 512


def read_png(path):
    data = path.read_bytes()
    at, idat, w, h = 8, b"", 0, 0
    while at < len(data):
        size = struct.unpack(">I", data[at:at + 4])[0]
        kind = data[at + 4:at + 8]
        body = data[at + 8:at + 8 + size]
        if kind == b"IHDR":
            w, h, depth, color = struct.unpack(">IIBB", body[:10])
            assert depth == 8 and color in (2, 6) and body[12] == 0, "unerwartetes PNG"
            channels = 4 if color == 6 else 3
        elif kind == b"IDAT":
            idat += body
        at += 12 + size
    raw = zlib.decompress(idat)
    stride = w * channels
    rows, prev, at = [], bytearray(stride), 0
    for _ in range(h):
        mode = raw[at]
        line = bytearray(raw[at + 1:at + 1 + stride])
        at += 1 + stride
        for i in range(stride):
            a = line[i - channels] if i >= channels else 0
            b = prev[i]
            c = prev[i - channels] if i >= channels else 0
            if mode == 1:
                line[i] = (line[i] + a) & 255
            elif mode == 2:
                line[i] = (line[i] + b) & 255
            elif mode == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif mode == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        rows.append(line)
    return w, h, channels, rows


def red(r, g, b, instance):
    """Grün (bei Oberflächen-Symbolen auch Blau usw.) wird Rot; Braun bleibt."""
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    deg = h * 360
    if instance:
        change = 60 <= deg <= 175 and s > 0.2
    else:
        brown = 10 <= deg <= 48 and v < 0.8
        change = s > 0.25 and not brown
    if not change:
        return r, g, b
    r2, g2, b2 = colorsys.hsv_to_rgb(357 / 360, max(s, 0.6), v)
    return round(r2 * 255), round(g2 * 255), round(b2 * 255)


def pack(images):
    """Schreibt src/assets_data.blood. Je Bild: Namenslänge (1 Byte), Name,
    Datenlänge (4 Byte), Pixel als rohes Deflate. Ohne ZIP und Base64, damit die .exe klein bleibt."""
    out = bytearray()
    for name, pixels in images:
        deflate = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
        data = deflate.compress(pixels) + deflate.flush()
        out += bytes([len(name)]) + name.encode("ascii") + struct.pack("<I", len(data)) + data
    literal = "".join(f"\\x{byte:02x}" for byte in out)
    (ROOT / "src" / "assets_data.blood").write_text(
        "namespace bloodlauncher\n\n"
        "// Erzeugt von tools/assets.py aus art/prism - nicht von Hand ändern.\n"
        "// Icons und Bild aus Prism Launcher (GPL 3.0), rot umgefärbt; siehe art/prism/QUELLE.md.\n\n"
        f'const ASSETS: [u8; {len(out)}] = b"{literal}"\n',
        encoding="utf-8",
        newline="\n",
    )
    return len(out)


def main():
    jobs = []  # (Eintrag, Datei, Breite, Höhe, Art)
    for name, file in ACTIONS.items():
        for size in (16, 24):
            jobs.append((f"{name}@{size}", file, size, size, "action"))
    for name in INSTANCE:
        for size in (48, 80):
            jobs.append((f"i_{name}@{size}", f"i_{name}.svg", size, size, "instance"))
    jobs.append(("kitteh", "kitteh.png", CAT_W, CAT_H, "image"))
    # Blood-Launcher-Logo (eigene Datei) für "About"
    jobs.append(("logo", "../logo.png", 72, 72, "image"))

    # Eigene Radio-Knöpfe (geglättete Kreise)
    for name in ("radio", "radio_on"):
        jobs.append((f"{name}@14", f"../ui/{name}.svg", 14, 14, "image"))
    # Trennlinie der Gruppen: Weiß mit 5 % Deckkraft, wird gestreckt
    jobs.append(("line", "../ui/line.svg", 4, 4, "image"))

    # Alles auf eine durchsichtige Seite legen und einmal fotografieren.
    page_w, x, y, line = 1200, 0, 0, 0
    placed, html = [], '<!doctype html><body style="margin:0;background:transparent">'
    for job in jobs:
        _, file, w, h, _ = job
        if x + w > page_w:
            x, y, line = 0, y + line + 4, 0
        uri = (ART / file).as_uri()
        html += f'<img src="{uri}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;object-fit:contain">'
        placed.append((job, x, y))
        x, line = x + w + 4, max(line, h)
    height = y + line + 200

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = pathlib.Path(tmp)
        page, shot = tmp / "page.html", tmp / "shot.png"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [EDGE, "--headless=new", "--disable-gpu", "--force-device-scale-factor=1",
             "--default-background-color=00000000", f"--user-data-dir={tmp / 'profile'}",
             f"--screenshot={shot}", f"--window-size={page_w},{height}", page.as_uri()],
            check=True, timeout=180,
        )
        sw, sh, channels, rows = read_png(shot)
    assert channels == 4 and sw >= page_w and sh >= y + line, (sw, sh, channels)

    images = []
    for (entry, _, w, h, kind), px, py in placed:
        pixels = bytearray(struct.pack("<HH", w, h))
        visible = 0
        for row in range(h):
            source = rows[py + row]
            for col in range(w):
                r, g, b, a = source[(px + col) * 4:(px + col) * 4 + 4]
                if kind != "image":
                    r, g, b = red(r, g, b, kind == "instance")
                visible += a > 0
                # BGRA mit vorab eingerechneter Deckkraft, wie AlphaBlend es will
                pixels += bytes((b * a // 255, g * a // 255, r * a // 255, a))
        assert visible, f"leeres Bild: {entry}"
        images.append((entry, bytes(pixels)))

    print(f"{len(jobs)} Bilder, gepackt {pack(images) // 1024} KB")


if __name__ == "__main__":
    main()
