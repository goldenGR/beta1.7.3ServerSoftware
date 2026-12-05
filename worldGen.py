# import struct
# import zlib
# import sys
import random
import math
#import perlin

# def build_chunk():
#     blocks = bytearray(16 * 16 * 128)
#     metadata = bytearray(16384)
#     blocklight = bytearray(16384)
#     skylight = bytearray(16384)

#     # Block layout: YZX
#     for x in range(16):
#         for z in range(16):
#             for y in range(128):
#                 index = y + (z * 128) + (x * 128 * 16)

#                 if y == 63:
#                     blocks[index] = 2       # Grass
#                 elif 60 <= y < 63:
#                     blocks[index] = 3       # Dirt
#                 elif y < 60:
#                     blocks[index] = 1       # Stone

#                 # Sky lighting: 15 above the surface
#                 if y > 63:
#                     light_index = index // 2
#                     if index % 2 == 0:
#                         skylight[light_index] |= 0x0F
#                     else:
#                         skylight[light_index] |= 0xF0

#     return bytes(blocks + metadata + blocklight + skylight)


# directions = [
#     (1, 0),
#     (-1, 0),
#     (0, 1),
#     (0, -1)
# ]

# def buildGradient(seed, cords):
#     rng = random.Random((seed, cords[0], cords[1]).__hash__())
#     return directions[rng.randint(0, 3)]

# def build_chunk(chunkX, chunkZ, seed):
#     gradients = []
#     for x in range(16):
#         for z in range(16):
#             worldX = chunkX * 16 + x
#             worldZ = chunkZ * 16 + z
#             first = (worldX, worldZ)
#             sec = (worldX+1, worldZ)
#             thir = (worldX, worldZ+1)
#             last = (worldX+1, worldZ+1)
#             gradients.append({first:    buildGradient(seed, first)})
#             gradients.append({sec:      buildGradient(seed, sec)})
#             gradients.append({thir:     buildGradient(seed, thir)})
#             gradients.append({last:     buildGradient(seed, last)})

#     return gradients

# def dot_product(gradient, gradientPos, point):
#     dis = (point[0] - gradientPos[0], point[1] - gradientPos[1])
#     product = dis[0] * gradient[0] + dis[1] * gradient[1]
#     return product

# got of internet 
class SeededPerlin:
    def __init__(self, seed):
        p = list(range(256))
        random.Random(seed).shuffle(p)   # int seed -> deterministic
        self.p = p * 2

    @staticmethod
    def _fade(t): return t*t*t*(t*(t*6-15)+10)
    @staticmethod
    def _grad(h, x, y):
        h &= 7
        u, v = (x, y) if h < 4 else (y, x)
        return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)

    def two(self, x, y):
        X, Y = math.floor(x) & 255, math.floor(y) & 255
        x -= math.floor(x); y -= math.floor(y)
        u, v = self._fade(x), self._fade(y)
        p = self.p
        aa, ab = p[p[X]+Y],   p[p[X]+Y+1]
        ba, bb = p[p[X+1]+Y], p[p[X+1]+Y+1]
        l1 = self._grad(aa, x, y)     + u*(self._grad(ba, x-1, y)   - self._grad(aa, x, y))
        l2 = self._grad(ab, x, y-1)   + u*(self._grad(bb, x-1, y-1) - self._grad(ab, x, y-1))
        return l1 + v*(l2 - l1)

class World():
    def __init__(self, seed):
          self.noise = SeededPerlin(seed)

    def buildChunk(self, chunkX, chunkZ):
        blocks = bytearray(16 * 16 * 128)
        metadata = bytearray(16384)
        blocklight = bytearray(16384)
        skylight = bytearray(16384)

        chunkNoise = {}
        for x in range(16):
            for z in range(16):
                worldX = chunkX * 16 + x
                worldZ = chunkZ * 16 + z
                height = math.floor(self.noise.two(worldX*0.05, worldZ*0.05) * 3)
                top = 63 + height
                # chunkNoise[(x, z)] = height
                for y in range(top+1):
                                index = y + (z * 128) + (x * 128 * 16)

                                    
                                if y in (64, 65) and (x in (0, 15) or z in (0, 15)):
                                    blocks[index] = 85
                                elif y == 0: blocks[index] = 7 
                                elif y == top:
                                    blocks[index] = 2       # Grass
                                elif 60 <= y < top:
                                    blocks[index] = 3       # Dirt
                                elif y < 60:
                                    blocks[index] = 1       # Stone
                
                                # Sky lighting: 15 above the surface
                                if y > top:
                                    light_index = index // 2
                                    if index % 2 == 0:
                                        skylight[light_index] |= 0x0F
                                    else:
                                        skylight[light_index] |= 0xF0
                
        return (blocks, metadata, blocklight, skylight)
    
# print(buildChunk(1,0, 10))