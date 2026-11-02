"""Checks for the 0.7.20 tile writer: BC1 round trip and the mip locator.

    python test_worldmap_tiles.py
"""
import struct

import numpy as np

from mt_paths import GAME_CONTENT
from worldmap import _mip_spans, decode_bc1, encode_bc1

TILE = GAME_CONTENT / "MapTilePrototype/FullIslandR2/Tile_4_10_10.uexp"


def test_round_trip():
    rng = np.random.default_rng(1)
    # smooth gradient + noise: what map art looks like to a 4x4 block
    y, x = np.mgrid[0:64, 0:64]
    img = np.stack([x * 4, y * 4, (x + y) * 2], -1) + rng.integers(0, 8, (64, 64, 3))
    img = np.clip(img, 0, 255).astype(np.uint8)
    back = decode_bc1(encode_bc1(img), 64)
    err = np.abs(back.astype(int) - img).mean()
    assert err < 6, err
    flat = np.full((4, 4, 3), 77, np.uint8)            # c0 == c1 must not go black
    assert np.abs(decode_bc1(encode_bc1(flat), 4).astype(int) - 77).max() < 4


def test_vanilla_mips():
    b = TILE.read_bytes()
    spans = _mip_spans(b, 512)
    assert len(spans) == 10, len(spans)
    mip0 = decode_bc1(b[spans[0][0]:spans[0][1]], 512)
    mip1 = decode_bc1(b[spans[1][0]:spans[1][1]], 256)
    down = mip0.reshape(256, 2, 256, 2, 3).mean((1, 3))
    assert np.abs(down - mip1).mean() < 8              # mip 1 really is mip 0 halved
    # re-encoding vanilla pixels lands close to vanilla
    assert np.abs(decode_bc1(encode_bc1(np.clip(mip0, 0, 255).astype(np.uint8)), 512).astype(int) - mip0).mean() < 4


if __name__ == "__main__":
    test_round_trip()
    test_vanilla_mips()
    print("ok")
