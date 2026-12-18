# Generated from exact pinned inherited AST. Only cache=True differs.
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

@njit(cache=True)
def route_next(dt, t, score, side, th, groups, y, valid, prob, typ, out, slots, last, n, r, vn, vr, j):
    for i in range(len(dt) - 1, len(dt)):
        if typ == 5:
            while j < i and t[j] + 32000 <= dt[i]:
                if out[j] >= 0 and valid[j]:
                    s = out[j]
                    g = groups[j]
                    k = np.exp(-max(0.0, dt[i] - last[g]) / 1800000.0) if last[g] >= 0 else 1.0
                    n[g] *= k
                    r[g] *= k
                    vn[g] *= k
                    vr[g] *= k
                    last[g] = dt[i]
                    n[g, s] += 1
                    r[g, s] += (y[j, s] > 0) - prob[j, s]
                    best = int(y[j, 1] > y[j, 0])
                    if y[j, best] > 0 and y[j, 0] != y[j, 1]:
                        vn[g] += 1
                        vr[g] += 2 * best - 1 - (prob[j, 1] - prob[j, 0])
                j += 1
        s = side[i]
        sc = score[i]
        free = 0
        k0 = -1
        for k in range(3):
            if slots[k] < dt[i]:
                free += 1
                if k0 < 0:
                    k0 = k
        if free == 0:
            continue
        if typ == 3:
            sc -= 0.025 * (3 - free)
        if typ == 5:
            g = groups[i]
            k = np.exp(-max(0.0, dt[i] - last[g]) / 1800000.0) if last[g] >= 0 else 1.0
            n[g] *= k
            r[g] *= k
            vn[g] *= k
            vr[g] *= k
            last[g] = dt[i]
            a0 = r[g, 0] / (n[g, 0] + 40)
            a1 = r[g, 1] / (n[g, 1] + 40)
            cor = vr[g] / (vn[g] + 60)
            d = prob[i, 1] - prob[i, 0] + 0.4 * (a1 - a0) + 0.08 * cor
            if abs(d) > 0.12:
                s = int(d > 0)
            sc += 0.25 * (a1 if s else a0)
        if sc < th:
            continue
        if t[i] - dt[i] > 2000:
            slots[k0] = dt[i] + 2000
        else:
            out[i] = s
            slots[k0] = t[i] + 30000
    return j

@njit(cache=True)
def allocate_next(dt, t, score, side, th, groups, y, valid, path, p, typ, out, slots, last, n, r, vn, vr, j):
    for i in range(len(dt) - 1, len(dt)):
        while j < i and t[j] + 32000 <= dt[i]:
            if out[j] >= 0 and valid[j]:
                s = out[j]
                best = int(y[j, 1] > y[j, 0])
                good = y[j, best] > 0 and y[j, 0] != y[j, 1]
                for h in range(2):
                    g = groups[j, h + 1]
                    half = 1800000.0 if h == 0 else 7200000.0
                    k = np.exp(-max(0.0, dt[i] - last[h, g]) / half) if last[h, g] >= 0 else 1.0
                    last[h, g] = dt[i]
                    n[h, g] *= k
                    r[h, g] *= k
                    vn[h, g] *= k
                    vr[h, g] *= k
                    n[h, g, s] += 1
                    r[h, g, s, 0] += (y[j, s] > 0) - p[j, s, 0]
                    r[h, g, s, 1] += (y[j, s] > 20) - p[j, s, 1]
                    r[h, g, s, 2] += path[j, s, 2] / 30000.0 - p[j, s, 2]
                    if good:
                        vn[h, g] += 1
                        vr[h, g] += (2 * best - 1) * np.tanh(abs(y[j, 1] - y[j, 0]) / 100.0)
            j += 1
        s = side[i]
        sc = score[i]
        slot = -1
        for k in range(3):
            if slots[k] < dt[i]:
                slot = k
                break
        if slot < 0:
            continue
        corr = np.zeros(2)
        vcor = 0.0
        for h in range(2):
            g = groups[i, h + 1]
            half = 1800000.0 if h == 0 else 7200000.0
            k = np.exp(-max(0.0, dt[i] - last[h, g]) / half) if last[h, g] >= 0 else 1.0
            last[h, g] = dt[i]
            n[h, g] *= k
            r[h, g] *= k
            vn[h, g] *= k
            vr[h, g] *= k
            for a in range(2):
                corr[a] += (0.45 * r[h, g, a, 0] + 0.35 * r[h, g, a, 1] + 0.2 * r[h, g, a, 2]) / (n[h, g, a] + 45.0) * 0.5
            vcor += 0.5 * vr[h, g] / (vn[h, g] + 75.0)
        d = 0.55 * (p[i, 1, 0] - p[i, 0, 0]) + 0.3 * (p[i, 1, 1] - p[i, 0, 1]) + 0.15 * (p[i, 1, 2] - p[i, 0, 2]) + 0.55 * (corr[1] - corr[0]) + 0.12 * vcor
        if typ == 1 and abs(d) > 0.09:
            s = int(d > 0)
        sc += 0.28 * corr[s]
        if sc < th:
            continue
        if t[i] - dt[i] > 2000:
            slots[slot] = dt[i] + 2000
        else:
            out[i] = s
            slots[slot] = t[i] + 30000
    return j

@njit(cache=True)
def ema(sc, prev, last, ema1, ema2):
    k = np.exp(-min(60.0, (last - prev) / 30000.0))
    k2 = np.exp(-min(60.0, (last - prev) / 120000.0))
    out = np.float32(0.6 * (sc - ema1) + 0.4 * (sc - ema2))
    return (out, k * ema1 + (1 - k) * sc, k2 * ema2 + (1 - k2) * sc)
