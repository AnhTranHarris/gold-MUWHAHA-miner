"""Generated exact R4 transform; machine-code cache only."""
import numpy as np
from numba import njit
@njit(cache=True)
def digit(x, l, h):
    return 0 if x < l else 2 if x > h else 1

@njit(cache=True)
def keys(x, s):
    z = 1 if s == 0 else -1
    d = 0 if s == 0 else 1
    v = 2 if s == 0 else 5
    vopp = 3 if s == 0 else 4
    short = digit(z * x[2 * 16 + 6 + d], -0.25, 0.25)
    loc = digit((x[4 * 16 + 8 + d] - 0.5) * z, -0.2, 0.2)
    vol = digit(x[4 * 16 + v] - x[4 * 16 + vopp], -0.6, 0.6)
    htf = digit(z * x[9 * 16 + 6 + d], -0.12, 0.12)
    pressure = digit(x[2 * 16 + 12] * z, -0.03, 0.03)
    dc = digit(z * x[192 + 5], -0.5, 0.5)
    spread = digit(x[1 * 16 + 11], 15, 35)
    clock = digit(x[223], -0.5, 0.5)
    return np.array([0, short + 3 * loc, short + 3 * loc + 9 * vol + 27 * spread, loc + 3 * htf + 9 * dc + 27 * pressure + 81 * clock], np.int32)

@njit(cache=True)
def memory_last(t, dt, f, kind, complete, gap, x, y, net, duration, stats, last, h, lastf):
    horizons = np.array([120000.0, 900000.0, 7200000.0])
    output = np.zeros((1, 2, 3), np.float32)
    for i in range(len(t) - 1, len(t)):
        while h < i and t[h] + 30000 < dt[i]:
            if kind[h] > 0 and f[h] != lastf:
                lastf = f[h]
                if complete[h] and gap[h] <= 2000:
                    for s in range(2):
                        if not np.isfinite(net[h, s]) or duration[h, s] < 0 or duration[h, s] > 30000:
                            continue
                        k = keys(x[h], s)
                        targets = np.array([1.0, 1.0 if y[h, s, 0] > 0 else 0.0, np.arcsinh(y[h, s, 0] / 100.0), net[h, s] / 100.0])
                        tt = t[h] + 30000
                        for j in range(3):
                            for l in range(4):
                                b = k[l]
                                dec = np.exp(-max(0, tt - last[s, j, l, b]) / horizons[j])
                                stats[s, j, l, b, :] = stats[s, j, l, b, :] * dec + targets
                                last[s, j, l, b] = tt
            h += 1
        for s in range(2):
            k = keys(x[i], s)
            num = np.zeros(3)
            den = 0.0
            for j in range(3):
                for l in range(4):
                    b = k[l]
                    v = stats[s, j, l, b]
                    count = v[0] * np.exp(-max(0, dt[i] - last[s, j, l, b]) / horizons[j])
                    w = (l + 1) * count / (count + 8.0) / (j + 1)
                    if v[0] > 0:
                        num += w * v[1:] / v[0]
                        den += w
            if den > 0:
                output[0, s] = num / den
            else:
                output[0, s, 0] = 0.5
    return (output, h, lastf)
