#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aviator crash pusher — server-side twin of the game's time-based round sync.

Decrypts game.dat (gzip + XOR K1 + XOR K2), extracts CRASH_SEQUENCE, computes the
current round from UTC time exactly like the game (ANC / CTD / PCT / GR) and PUTs
the crash to Firebase /Signal/aviator_results.json at every round start.

Runs 24/7 with no device and no browser (GitHub Actions workflow).
"""
import gzip, json, math, os, re, sys, time, urllib.request

NODE = 'https://pyment-html-default-rtdb.firebaseio.com/Signal/aviator_results.json'
ANC = 1704067200
CTD, PCT, GR = 5.0, 3.0, 0.06
K1 = b'Qz7#Lm2-Wp9!Rt4x'
K2 = b'Nb6$Vc1@Hj8!Ks3y'
HERE = os.path.dirname(os.path.abspath(__file__))


def xor(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def rDur(v):
    return CTD + math.log(v) / GR + PCT


def load_sequence(path=None):
    path = path or os.path.join(HERE, 'game.dat')
    raw = open(path, 'rb').read()
    txt = gzip.decompress(xor(xor(raw, K2), K1)).decode('utf-8', 'replace')
    m = re.search(r'CRASH_SEQUENCE\s*=\s*\[(.*?)\]', txt, re.S)
    if not m:
        raise SystemExit('CRASH_SEQUENCE not found in game.dat')
    return [float(x) for x in re.findall(r'[-+]?\d*\.?\d+', m.group(1))]


def build_tables(seq):
    rst, t = [], 0.0
    for v in seq:
        rst.append(t)
        t += rDur(v)
    return rst, t


def round_at(seq, rst, tct, now_ms):
    sc = ((now_ms / 1000.0 - ANC) % tct + tct) % tct
    lo, hi, idx = 0, len(rst) - 1, 0
    while lo <= hi:
        m = (lo + hi) >> 1
        if rst[m] <= sc:
            idx = m
            lo = m + 1
        else:
            hi = m - 1
    dur = rDur(seq[idx])
    el = sc - rst[idx]
    return idx, seq[idx], dur, el, dur - el


def put_result(crash, idx, ts):
    body = json.dumps({'crash': ('%.2f' % crash), 'ts': ts, 'round': idx}).encode()
    req = urllib.request.Request(NODE, data=body, method='PUT',
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status


def main():
    loop_sec = float(os.environ.get('LOOP_SECONDS', '0'))
    seq = load_sequence()
    rst, tct = build_tables(seq)
    print('sequence', len(seq), 'cycle', round(tct, 1), 's', flush=True)
    last_round, last_push, t0 = -1, 0, time.time()
    while True:
        now = int(time.time() * 1000)
        idx, crash, dur, el, to_next = round_at(seq, rst, tct, now)
        if idx != last_round or now - last_push > 4000:
            try:
                st = put_result(crash, idx, now)
                print(time.strftime('%H:%M:%S'), 'PUT', st, 'round', idx, 'crash %.2f' % crash,
                      'left %.1fs' % to_next, flush=True)
                last_round, last_push = idx, now
            except Exception as e:
                print('PUT fail', e, flush=True)
        if loop_sec and time.time() - t0 > loop_sec:
            break
        time.sleep(1)


if __name__ == '__main__':
    main()
