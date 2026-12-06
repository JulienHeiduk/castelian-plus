"""Petits outils d'émulation (cynes) pour Castelian+."""
from PIL import Image, ImageDraw


def pos(nes):
    """(angle, ligne) de la grenouille : angle = $B0 >> 3, ligne = ($B3:$B2) / 4."""
    return nes[0xB0] >> 3, ((nes[0xB3] << 8) | nes[0xB2]) / 4


def tower_index(nes):
    """N° de la tour en cours (0..7) du joueur courant ($0A,X avec X = $14)."""
    return nes[0x0A + nes[0x14]]


def grid(frames, cols, labels=None, scale=1):
    """Planche de captures avec une légende au-dessus de chacune."""
    labels = labels or [""] * len(frames)
    w, h, top = 256 * scale, 240 * scale, 14
    rows = (len(frames) + cols - 1) // cols
    im = Image.new("RGB", (cols * (w + 6), rows * (h + top + 6)), (255, 255, 255))
    d = ImageDraw.Draw(im)
    for i, f in enumerate(frames):
        x, y = (i % cols) * (w + 6), (i // cols) * (h + top + 6)
        im.paste(Image.fromarray(f[:, :, :3]).resize((w, h), Image.NEAREST), (x, y + top))
        d.text((x + 2, y + 1), str(labels[i] if i < len(labels) else "")[:48], fill=(0, 0, 0))
    return im


def strip(frames, every, crop=(0, 0, 256, 240), scale=1):
    sel = frames[::every]
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    im = Image.new("RGB", (len(sel) * cw * scale, ch * scale))
    for i, f in enumerate(sel):
        im.paste(Image.fromarray(f[:, :, :3]).crop(crop).resize((cw * scale, ch * scale), Image.NEAREST),
                 (i * cw * scale, 0))
    return im
