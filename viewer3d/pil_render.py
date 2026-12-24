"""PIL rasteriser for scene primitives. Used by tests and for exporting preview GIF/PNG."""
import math

from PIL import Image, ImageDraw, ImageFont

from .scene import COL, build_scene, default_camera


def _mix(c, d, t):
    return tuple(int(c[i] * (1 - t) + d[i] * t) for i in range(3))


def render_frame(anim_id, p, cam=None, size=(640, 420), labels=None, ss=2, **kw):
    w, h = size
    W, H = w * ss, h * ss
    cam = cam or default_camera(anim_id)
    prims, J, pose = build_scene(anim_id, p, cam, W, H, labels=labels, **kw)
    img = Image.new("RGB", (W, H), COL["bg_top"])
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        d.line([(0, y), (W, y)], fill=_mix(COL["bg_top"], COL["bg_bot"], y / H) + (255,))
    try:
        font = ImageFont.load_default(size=11 * ss)
    except TypeError:
        font = ImageFont.load_default()
    for q in prims:
        al = int(255 * q.get("alpha", 1.0))
        t = q["t"]
        if t == "image":
            layer = Image.fromarray(q["rgba"], "RGBA")
            img.paste(layer, (0, 0), layer)
        elif t == "line":
            pts = q["pts"]
            if q.get("dash"):
                (x0, y0), (x1, y1) = pts
                n = max(1, int(math.hypot(x1 - x0, y1 - y0) / (10 * ss)))
                for i in range(n):
                    if i % 2 == 0:
                        d.line([(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n),
                                (x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n)],
                               fill=q["color"] + (al,), width=int(q["width"] * ss))
            else:
                d.line(pts, fill=q["color"] + (al,), width=max(1, int(q["width"] * ss)))
        elif t == "poly":
            d.polygon(q["pts"], fill=q["color"] + (al,))
            if q.get("outline"):
                d.line(q["pts"] + [q["pts"][0]], fill=q["outline"] + (120,), width=ss)
        elif t == "capsule":
            ax, ay = q["a"]
            bx, by = q["b"]
            ra, rb = q["ra"], q["rb"]
            col = q["color"]
            if q.get("flat"):
                _capsule(d, ax, ay, bx, by, ra, rb, col + (al,))
            elif q.get("glow"):
                for k, a2 in ((1.5, 0.10), (1.25, 0.2)):
                    _capsule(d, ax, ay, bx, by, ra * k, rb * k, col + (int(255 * a2 * q.get("alpha", 1)),))
                _capsule(d, ax, ay, bx, by, ra, rb, col + (al,))
            else:
                _capsule(d, ax, ay, bx, by, ra * 1.06, rb * 1.06, COL["body_dark"] + (255,))
                _capsule(d, ax, ay, bx, by, ra, rb, col + (255,))
                _capsule(d, ax - ra * 0.18, ay - ra * 0.22, bx - rb * 0.18, by - rb * 0.22, ra * 0.45, rb * 0.45,
                         COL["body_light"] + (90,))
        elif t == "sphere":
            cx, cy = q["c"]
            r = q["r"]
            col = q["color"]
            d.ellipse([cx - r * 1.05, cy - r * 1.05, cx + r * 1.05, cy + r * 1.05], fill=COL["body_dark"] + (al,))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (al,))
            if q.get("name") == "head":
                d.ellipse([cx - r * 0.55, cy - r * 0.7, cx + r * 0.1, cy - r * 0.1], fill=COL["body_light"] + (100,))
        elif t == "text":
            d.text(q["pos"], q["text"], fill=q["color"] + (255,), font=font)
    return img.resize((w, h), Image.LANCZOS), J, pose


def _capsule(d, ax, ay, bx, by, ra, rb, fill):
    ang = math.atan2(by - ay, bx - ax) + math.pi / 2
    dx, dy = math.cos(ang), math.sin(ang)
    d.polygon([(ax + dx * ra, ay + dy * ra), (bx + dx * rb, by + dy * rb),
               (bx - dx * rb, by - dy * rb), (ax - dx * ra, ay - dy * ra)], fill=fill)
    d.ellipse([ax - ra, ay - ra, ax + ra, ay + ra], fill=fill)
    d.ellipse([bx - rb, by - rb, bx + rb, by + rb], fill=fill)


def contact_sheet(anim_id, phases=(0.0, 0.125, 0.25, 0.375, 0.5, 0.75), size=(360, 260), cam=None, cols=3):
    frames = [render_frame(anim_id, p, cam=cam, size=size)[0] for p in phases]
    rows = math.ceil(len(frames) / cols)
    sheet = Image.new("RGB", (size[0] * cols, size[1] * rows))
    for i, f in enumerate(frames):
        sheet.paste(f, ((i % cols) * size[0], (i // cols) * size[1]))
    return sheet


def export_gif(anim_id, path, frames=36, size=(480, 320), cam=None, fps=24):
    imgs = [render_frame(anim_id, i / frames, cam=cam, size=size)[0] for i in range(frames)]
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=int(1000 / fps), loop=0, optimize=True)
