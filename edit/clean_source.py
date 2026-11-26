"""Xóa logo TikTok (vá đúng nét chữ bằng inpaint) + làm nét, nâng lên 1080x1920 30fps.
Chạy: python clean_source.py <video_goc> <maskL.png> <maskR.png> <t_doi_vi_tri> <t_ket_thuc> <out.mp4>
maskL dùng trước t_doi_vi_tri, maskR dùng sau (khoảng ±0.25s quanh mốc dùng cả hai)."""
import subprocess, sys
import cv2
import numpy as np

SRC, ML, MR, TSW, TEND, OUT = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
mL, mR = cv2.imread(ML, 0), cv2.imread(MR, 0)
H, W = mL.shape
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-t", str(TEND), "-vf", "fps=30", "-f", "rawvideo",
                        "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                        "-r", "30", "-i", "-", "-ss", "0", "-t", str(TEND), "-i", SRC, "-map", "0:v", "-map", "1:a",
                        "-vf", "hqdn3d=1.5:1.5:3:3,scale=1080:1920:flags=lanczos,cas=0.7,unsharp=5:5:0.5:5:5:0",
                        "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "copy", OUT],
                       stdin=subprocess.PIPE)
fs = W * H * 3
i = 0
while True:
    buf = dec.stdout.read(fs)
    if len(buf) < fs:
        break
    t = i / 30
    fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    m = np.zeros_like(mL)
    if t < TSW + 0.25:
        m |= mL
    if t > TSW - 0.25:
        m |= mR
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = max(ys.min() - 12, 0), min(ys.max() + 12, H), max(xs.min() - 12, 0), min(xs.max() + 12, W)
    fr[y0:y1, x0:x1] = cv2.inpaint(fr[y0:y1, x0:x1], m[y0:y1, x0:x1], 5, cv2.INPAINT_TELEA)
    enc.stdin.write(fr.tobytes())
    i += 1
enc.stdin.close()
enc.wait()
print("frames", i)
