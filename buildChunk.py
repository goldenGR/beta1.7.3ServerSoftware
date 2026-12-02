import struct
import zlib

def build_chunk():
    blocks = bytearray(16 * 16 * 128)
    metadata = bytearray(16384)
    blocklight = bytearray(16384)
    skylight = bytearray(16384)

    # Block layout: YZX
    for x in range(16):
        for z in range(16):
            for y in range(128):
                index = y + (z * 128) + (x * 128 * 16)

                if y == 63:
                    blocks[index] = 2       # Grass
                elif 60 <= y < 63:
                    blocks[index] = 3       # Dirt
                elif y < 60:
                    blocks[index] = 1       # Stone

                # Sky lighting: 15 above the surface
                if y > 63:
                    light_index = index // 2
                    if index % 2 == 0:
                        skylight[light_index] |= 0x0F
                    else:
                        skylight[light_index] |= 0xF0

    return bytes(blocks + metadata + blocklight + skylight)

print(build_chunk())