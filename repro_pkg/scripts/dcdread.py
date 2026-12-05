"""Reader for OpenMM-written DCD (276-byte header, 3 coord records per frame, no unit cell)."""
import struct, os
import numpy as np

HEADER = 276

def frame_count(path, natoms):
    fb = 24 + 12*natoms
    return max(0, (os.path.getsize(path) - HEADER)//fb)

def read_frames(path, natoms, keep=1, start=0):
    fb = 24 + 12*natoms
    n = frame_count(path, natoms)
    idx = list(range(start, n, keep))
    out = np.empty((len(idx), natoms, 3), dtype='float32')
    f = open(path, 'rb')
    nb = 4*natoms
    got = 0
    for j, k in enumerate(idx):
        f.seek(HEADER + k*fb)
        rec = f.read(fb)
        if len(rec) < fb:
            break
        out[j, :, 0] = np.frombuffer(rec[4:4+nb], '<f4')
        out[j, :, 1] = np.frombuffer(rec[12+nb:12+2*nb], '<f4')
        out[j, :, 2] = np.frombuffer(rec[20+2*nb:20+3*nb], '<f4')
        got += 1
    f.close()
    return out[:got]
