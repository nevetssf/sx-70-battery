"""Small offline renderer for build123d shapes: orthographic views, shaded, with CAD edges.
No GPU or Blender needed (numpy z-buffer). Used for review images of housing concepts.

    from render import Scene
    sc = Scene()
    sc.add(shape, (0.8, 0.8, 0.8))
    img = sc.render(azim=-35, elev=25, px_per_mm=12)   # PIL image
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _view_basis(azim, elev):
    """Camera looking at the origin from direction (azim, elev) in degrees. azim 0 = from
    the front (-y), positive turns toward +x (the right side)."""
    a, e = np.radians(azim), np.radians(elev)
    to_cam = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    up = np.array([0.0, 0.0, 1.0])
    if abs(to_cam @ up) > 0.99:
        up = np.array([0.0, 1.0, 0.0]) if to_cam[2] < 0 else np.array([0.0, -1.0, 0.0])
    right = np.cross(up, to_cam); right /= np.linalg.norm(right)
    true_up = np.cross(to_cam, right)
    return right, true_up, to_cam


class Scene:
    def __init__(self, tol=0.05, ang=0.2):
        self.meshes = []   # (verts, tris, vnormals, color, face_id per tri)
        self.tol, self.ang = tol, ang
        self._fid = 1

    def add(self, shape, color, highlight_plane=None, hl_color=None):
        """Add a shape. Faces lying in highlight_plane=(point, normal) get hl_color
        (used to colour section cuts)."""
        if shape is None:
            return
        for face in shape.faces():
            vs, ts = None, None
            for k in (1, 3, 10):
                try:
                    vs, ts = face.tessellate(self.tol * k, self.ang * k)
                    if ts:
                        break
                except Exception:
                    pass
            if not ts:
                continue
            v = np.array([(p.X, p.Y, p.Z) for p in vs], float)
            t = np.array(ts, int)
            tn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
            vn = np.zeros_like(v)
            for k in range(3):
                np.add.at(vn, t[:, k], tn)
            vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
            col = color
            if highlight_plane is not None:
                p0, n = (np.asarray(x, float) for x in highlight_plane)
                if np.all(np.abs((v - p0) @ n) < 1e-3):
                    col = hl_color
            self.meshes.append((v, t, vn, np.asarray(col, float), self._fid))
            self._fid += 1

    def bounds(self):
        allv = np.vstack([m[0] for m in self.meshes])
        return allv.min(0), allv.max(0)

    def render(self, azim=-35, elev=25, px_per_mm=10, center=None, size=None, ss=2,
               bg=(1.0, 1.0, 1.0), edge=True):
        right, up, to_cam = _view_basis(azim, elev)
        lo, hi = self.bounds()
        if center is None:
            center = (lo + hi) / 2
        center = np.asarray(center, float)
        s = px_per_mm * ss
        if size is None:
            corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            pr = (corners - center) @ np.stack([right, up]).T
            ext = np.abs(pr).max(0) * 2 + 12
            size = (int(ext[0] * px_per_mm), int(ext[1] * px_per_mm))
        Wp, Hp = size[0] * ss, size[1] * ss
        zbuf = np.full((Hp, Wp), -np.inf)
        nbuf = np.zeros((Hp, Wp, 3))
        cbuf = np.zeros((Hp, Wp, 3))
        fbuf = np.zeros((Hp, Wp), np.int32)

        for v, t, vn, col, fid in self.meshes:
            rel = v - center
            sx = rel @ right * s + Wp / 2
            sy = Hp / 2 - rel @ up * s
            sz = rel @ to_cam
            for tri in t:
                x = sx[tri]; y = sy[tri]
                x0, x1 = int(max(np.floor(x.min()), 0)), int(min(np.ceil(x.max()), Wp - 1))
                y0, y1 = int(max(np.floor(y.min()), 0)), int(min(np.ceil(y.max()), Hp - 1))
                if x0 > x1 or y0 > y1:
                    continue
                den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
                if abs(den) < 1e-9:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
                w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
                w2 = 1 - w0 - w1
                m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
                if not m.any():
                    continue
                z = w0 * sz[tri[0]] + w1 * sz[tri[1]] + w2 * sz[tri[2]]
                zb = zbuf[y0:y1 + 1, x0:x1 + 1]
                m &= z > zb
                if not m.any():
                    continue
                zb[m] = z[m]
                n = (w0[..., None] * vn[tri[0]] + w1[..., None] * vn[tri[1]] + w2[..., None] * vn[tri[2]])
                nbuf[y0:y1 + 1, x0:x1 + 1][m] = n[m]
                cbuf[y0:y1 + 1, x0:x1 + 1][m] = col
                fbuf[y0:y1 + 1, x0:x1 + 1][m] = fid

        n = nbuf / (np.linalg.norm(nbuf, axis=2, keepdims=True) + 1e-12)
        flip = (n @ to_cam) < 0                      # back faces seen through cut openings
        n[flip] *= -1
        l1 = 0.75 * right * -0.5 + up * 0.8 + to_cam * 0.9; l1 /= np.linalg.norm(l1)
        l2 = right * 0.9 - up * 0.2 + to_cam * 0.4; l2 /= np.linalg.norm(l2)
        h = l1 + to_cam; h /= np.linalg.norm(h)
        diff = 0.62 * np.clip(n @ l1, 0, 1) + 0.22 * np.clip(n @ l2, 0, 1)
        spec = 0.18 * np.clip(n @ h, 0, 1) ** 40
        img = cbuf * (0.33 + diff)[..., None] + spec[..., None]
        bgimg = np.ones_like(img) * np.asarray(bg)
        mask = np.isfinite(zbuf)
        img = np.where(mask[..., None], img, bgimg)

        if edge:
            e = np.zeros((Hp, Wp), bool)
            e[:, 1:] |= fbuf[:, 1:] != fbuf[:, :-1]
            e[1:, :] |= fbuf[1:, :] != fbuf[:-1, :]
            zf = np.where(mask, zbuf, -1e3)
            e[:, 1:] |= np.abs(zf[:, 1:] - zf[:, :-1]) > 0.8
            e[1:, :] |= np.abs(zf[1:, :] - zf[:-1, :]) > 0.8
            img[e] = img[e] * 0.35
        img = np.clip(img, 0, 1)
        im = Image.fromarray((img * 255).astype(np.uint8))
        if ss > 1:
            im = im.resize((size[0], size[1]), Image.LANCZOS)
        return im


def font(sz):
    for f in ["/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/Helvetica.ttc",
              "/Library/Fonts/Arial.ttf"]:
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()
