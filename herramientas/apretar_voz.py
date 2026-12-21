"""Voz en off sin espacios, ritmo TikTok: acorta los silencios largos SIN comerse palabras (corta por energía, no por la transcripción).

  python -P apretar_voz.py <voz.mp3|wav> <salida.wav> [--umbral -36] [--min 0.12] [--deja 0.07]
      --umbral  dB por debajo de los cuales es silencio · --min  silencio más corto que se toca · --deja  cuánto queda

Después: transcribí la salida y comparala con el guion. Si falta una palabra, subí --deja o bajá --umbral y repetí.
"""
import subprocess, sys, wave
import numpy as np

a = sys.argv[1:]
if len(a) < 2:
    raise SystemExit(__doc__)
op = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
UMB, MINS, DEJA = op("--umbral", -36.0), int(op("--min", 0.12) * 100), int(op("--deja", 0.07) * 100)
SR, F, CAB, COLA, XF = 48000, 480, 5, 12, 240                       # cuadros de 10 ms; fundido de 5 ms en cada unión
raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", a[0], "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
n = len(x) // F
if not n:
    raise SystemExit("PARADO: no pude leer el audio " + a[0])
db = 20 * np.log10(np.sqrt((x[:n * F].reshape(n, F) ** 2).mean(1) + 1e-12))
s = db < UMB; voz = np.where(~s)[0]
if not len(voz):
    raise SystemExit("PARADO: todo el audio está por debajo del umbral; probá --umbral -45")
p, u = voz[0], voz[-1]
tramos, i, k, sac = [], max(0, p - CAB), p, 0.0
while k < u:
    if s[k]:
        j = k
        while j < u and s[j]:
            j += 1
        if j - k >= MINS and j - k > DEJA:
            tramos.append((i, k + DEJA // 2)); i = j - (DEJA - DEJA // 2); sac += (j - k - DEJA) / 100
        k = j
    else:
        k += 1
tramos.append((i, min(n, u + COLA)))
out = np.zeros(0, np.float32)
for ta, tb in tramos:
    seg = x[ta * F:tb * F].copy()
    seg[:XF] *= np.linspace(0, 1, XF); seg[-XF:] *= np.linspace(1, 0, XF)
    out = np.concatenate([out, seg])
w = wave.open(a[1], "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print(f"{n / 100:.2f} s → {len(out) / SR:.2f} s · {len(tramos) - 1} silencios apretados (−{sac:.2f} s). Ahora transcribila y comparala con el guion.")
