"""Post grade for a rendered frame (cv2/numpy): bloom on the bright parts, split-toned colour (cool shadows, warm highlights), vignette, fine grain.
python grade.py in.png out.png   |   import grade; grade.grade(img_bgr_uint8, frame_seed) -> img"""
import sys, numpy as np, cv2


def grade(img, seed=0, bloom=0.22, vignette=0.28, grain=0.012):
    f = img.astype(np.float32) / 255.0
    lum = f.mean(axis=2, keepdims=True)
    # bloom: blur what is above a threshold at two radii and add it back
    hi = np.clip(f - 0.72, 0, None) * 2.2
    h, w = f.shape[:2]
    g = cv2.GaussianBlur(hi, (0, 0), w / 90.0) + 0.6 * cv2.GaussianBlur(hi, (0, 0), w / 28.0)
    f = f + bloom * g
    # split tone: cool shadows, warm highlights
    lum2 = lum[:, :, 0]; sh = np.clip(1.0 - lum2 * 2.0, 0, 1); hl = np.clip(lum2 * 2.0 - 1.0, 0, 1)
    f[:, :, 0] += 0.020 * sh - 0.010 * hl         # B
    f[:, :, 1] += 0.004 * sh + 0.000 * hl         # G
    f[:, :, 2] += -0.010 * sh + 0.022 * hl        # R
    # a slight S curve for contrast
    f = np.clip(f, 0, 1)
    f = f * f * (3 - 2 * f) * 0.35 + f * 0.65
    # vignette
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    f *= (1.0 - vignette * np.clip(d - 0.55, 0, None) ** 1.6)[:, :, None]
    # grain (different every frame, stronger in the shadows)
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h, w, 1)).astype(np.float32)
    f += grain * n * (1.15 - lum)
    return np.clip(f * 255 + 0.5, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    im = cv2.imread(sys.argv[1])
    cv2.imwrite(sys.argv[2], grade(im))
