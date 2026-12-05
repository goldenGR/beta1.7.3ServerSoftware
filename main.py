from datetime import datetime
import time
import json
import math
import random
import socket
import struct
import os
import threading
import zlib
from constants import instaBreakBlocks, blockIds, itemIds
from worldGen import World
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

host = ''
port = 25565

SERVER_SEED = 80085

# BASIC START
s.bind((host, port))
s.listen(5)


entitys         = {}
onlinePlayers   = {}
players_lock    = threading.Lock()
EID             = 1

playerColors = {
    "golden": "§6",
    "golden2": "§d"
}

def log(msg):
    print(f"{datetime.now()} | {msg}")

def getPlayerByUsername( username):
    for sock, data in onlinePlayers.items():
        if data["username"] == username:
            return sock, data
    return None, None

def getEntityByEID(eid):
    if eid in entitys:
        return eid, entitys[eid], "entity"
    
    for sock, data in onlinePlayers.items():
        if data["EID"] == eid:
            return sock, data, "player"
    return None, None

def getSocketByData(data):
    with players_lock:
        for sock, d in onlinePlayers.items():
            if d is data:
                return sock
    return None

def isInPlayer(x, y, z):
    for player in onlinePlayers.values():
        if (math.floor(player["x"]) == x and (math.floor(player["y"]) == y or math.floor(player["y"]) + 1 == y)and math.floor(player["z"]) == z):
            return True
    return False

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

#                 if y in (64, 65) and (x in (0, 15) or z in (0, 15)):
#                     blocks[index] = 85
#                 if y == 63:
#                     blocks[index] = 2       # Grass
#                 elif 60 <= y < 63:
#                     blocks[index] = 3       # Dirt
#                 elif y < 60:
#                     blocks[index] = 1       # Stone

#                 # Sky lighting: 15 above the surface
#                 if y > 61:
#                     light_index = index // 2
#                     if index % 2 == 0:
#                         skylight[light_index] |= 0x0F
#                     else:
#                         skylight[light_index] |= 0xF0

#     return (blocks, metadata, blocklight, skylight)

world = World(SERVER_SEED)

chunks = {
    # (0, 0): world.buildChunk(0, 0),
    # (1, 0): world.buildChunk(1, 0),
    # (1, 1): world.buildChunk(1, 1),
    # (0, 1): world.buildChunk(0, 1),
    # (2, 0): world.buildChunk(2, 0),
    # (0, 2): world.buildChunk(0, 2),
}
for i in range(6):
    for j in range(6):
        chunks[(i, j)] = world.buildChunk(i, j)

def setBlock(x, y, z, block=0):
    if not (0 <= y < 128):
        return 0
    c = chunks.get((x >> 4, z >> 4))   # >> 4 floors correctly for negatives too
    if c is None:
        return 0

    b, m, bl, sl = c
    index = y + ((z & 15) * 128) + ((x & 15) * 128 * 16)
    b[index] = block

    mi = index // 2
    if index % 2 == 0:
        m[mi] &= 0xF0
    else:
        m[mi] &= 0x0F
    return 1

def getBlock(x, y, z):
    if not (0 <= y < 128):
        return 0
    c = chunks.get((x >> 4, z >> 4))
    if c is None:
        return 0
    return c[0][y + ((z & 15) * 128) + ((x & 15) * 128 * 16)]

def newInv():
    return {i: [-1, 0, 0] for i in range(46)}

def setInv(p, slot, item, count, damage):
    p["inv"][slot] = [item, count ,damage]

def getSlot(p, slot):
    return p["inv"][slot]

def removeOne(inv, slot):
    s = inv[slot]
    s[1] -= 1
    if s[1] <= 0:
        inv[slot] = [-1, 0, 0]
        return 1
    return 0

SLOT_ORDER = (*range(36, 45), *range(9, 36)) 

def getEmptyInvSlot(p, itemId=-1):
    get = p["inv"].get
    empty = None
    for i in SLOT_ORDER:
        item = get(i)
        if item[0] == itemId and item[1] < 64:
            return i
        if empty is None and item[0] == -1:
            empty = i
    return empty

def random_hex_string(length=6):
    return os.urandom(length).hex()

def recv_exact(sock, length):
    data = b""

    while len(data) < length:
        chunk = sock.recv(length - len(data))

        if not chunk:
            raise ConnectionError("Client disconnected")

        data += chunk

    return data

def read_byte(sock):
    return struct.unpack(">B", recv_exact(sock, 1))[0]

def read_bool(sock):
    return struct.unpack(">?", recv_exact(sock, 1))[0]

def read_int(sock):
    return struct.unpack(">i", recv_exact(sock, 4))[0]

def read_float(sock):
    return struct.unpack(">f", recv_exact(sock, 4))[0]

def read_long(sock):
    return struct.unpack(">q", recv_exact(sock, 8))[0]

def read_short(sock):
    return struct.unpack(">h", recv_exact(sock, 2))[0]

def read_double(sock):
    return struct.unpack(">d", recv_exact(sock, 8))[0]

def read_string16(sock):
    length = struct.unpack(">H", recv_exact(sock, 2))[0]
    return recv_exact(sock, length * 2).decode("utf-16-be")

def write_string16(s):
    return struct.pack(">H", len(s)) + s.encode("utf-16-be")

def buildLoginResponse(eid):
    packetId = 0x01
    entityId = eid
    unknown = ""
    mapSeed = 971768181197178410
    dimension = 0

    unknown_bytes = unknown.encode("utf-16-be")

    payload = (
        struct.pack(">i", entityId) +
        struct.pack(">h", len(unknown_bytes) // 2) +
        unknown_bytes +
        struct.pack(">qb", mapSeed, dimension)
    )
    return struct.pack(">B", packetId) + payload

def buildHandshakeResponse():
    packetId = 0x02
    connectionHash = "-"
    connectionHash = connectionHash.encode("utf-16-be")
    payload = struct.pack(">h", len(connectionHash) // 2) + connectionHash
    return struct.pack(">B", packetId) + payload

def buildSpawnPosition():
    packetId = 0x06
    x = 5
    y = 66
    z = 5

    payload = (
        struct.pack(">i", x) +
        struct.pack(">i", y) +
        struct.pack(">i", z) 
    )
    return struct.pack(">B", packetId) + payload

def buildPreChunk(x = 0, z = 0):
    packetId = 0x32;
    mode = 1
    payload = (struct.pack(">ii?", x, z, mode))
    
    return struct.pack(">B", packetId) + payload

def buildMapChunk(x, z, chunk):
    b, m, bl, sl  = chunk
    raw = bytes(b+m+bl+sl)
    compressed = zlib.compress(raw)

    packet_id = 0x33

    header = struct.pack(
        ">iihBBBi",
        x * 16,       
        0,            
        z * 16,      
        15,           
        127,          
        15,           
        len(compressed)
    )

    return bytes([packet_id]) + header + compressed

def buildPlayerPositionAndLook():
    packet_id = 0x0D

    x = 5
    y = 66
    stance = y + 1.62
    z = 5
    yaw = 0.0
    pitch = 0.0
    onGround = 1

    payload = struct.pack(
        ">ddddff?",
        x,
        stance,
        y,
        z,
        yaw,
        pitch,
        onGround    
    )

    return bytes([packet_id]) + payload

def buildExplosion(x,y,z):
    packet_id = 0x3C

    radius = 3

    offsets = [
        (dx, dy, dz)
        for dx in range(-radius, radius + 1)
        for dy in range(-radius, radius + 1)
        for dz in range(-radius, radius + 1)
        if dx*dx + dy*dy + dz*dz <= radius*radius
    ]
    records = b"".join(struct.pack(">bbb", dx, dy, dz) for dx, dy, dz in offsets)
    count = len(offsets)   # derive it, don't hardcode it

    payload = struct.pack(
        ">dddfi",
        x,
        y,
        z,
        radius,
        count,
    )

    return bytes([packet_id]) + payload + records

def buildBlockChange(x, y, z, blockId, blockData):
    packet_id = 0x35

    payload = struct.pack(
        ">iBiBB",
        x,
        y,
        z,  
        blockId,
        blockData 
    )

    return bytes([packet_id]) + payload

def buildEntity(EID):
    packet_id = 0x1e

    payload = struct.pack(
        ">i",
        EID
    )

    return bytes([packet_id]) + payload

def buildMobSpawn(EID, type, x, y, z, yaw, pitch, dataStream=0x7F):
    packet_id = 0x18

    payload = struct.pack(
        ">iBiiiBBB",
        EID,
        type,
        int(x * 32),
        int(y * 32),
        int(z * 32),
        int(yaw * 256 / 360) & 0xFF,
        int(pitch * 256 / 360) & 0xFF,
        dataStream,
    )

    return bytes([packet_id]) + payload

def buildEntityTeleport(EID, x, y, z, yaw, pitch):
    packet_id = 0x22

    payload = struct.pack(
        ">iiiiBB",
        EID,
        int(x * 32),
        int(y * 32),
        int(z * 32),
        int(yaw * 256 / 360) & 0xFF,
        int(pitch * 256 / 360) & 0xFF,
    )

    return bytes([packet_id]) + payload

def buildDestroyEntity(EID):
    packet_id = 0x1D

    payload = struct.pack(
        ">i",
        EID,
    )

    return bytes([packet_id]) + payload

def buildNamedEntitySpawn(EID, name, x, y, z, yaw, pitch, currentItem=0):
    packet_id = 0x14

    payload = (
        struct.pack(
            ">iH",
            EID,
            len(name),
        ) 
        + name.encode("utf-16-be") 
        + struct.pack(
            ">iiiBBh",
            int(x * 32),
            int(y * 32),
            int(z * 32),
            int(yaw * 256 / 360) & 0xFF,
            int(pitch * 256 / 360) & 0xFF,
            max(0, currentItem),                       
        )
    )

    return bytes([packet_id]) + payload

def buildEntityEquipment(EID, slot, ID, dmg):
    packet_id = 0x05

    payload = struct.pack(
        ">ihhh",
        EID,
        slot,
        ID,
        dmg
    )

    return bytes([packet_id]) + payload

def buildAnimation(EID, animate):
    packet_id = 0x12

    payload = struct.pack(
        ">iB",
        EID,
        animate,
    )

    return bytes([packet_id]) + payload

def buildPickupSpawn(EID, item, count, damage, x, y, z, rotation, pitch, roll):
    packet_id = 0x15

    payload = struct.pack(
        ">ihBhiiiBBB",
        EID,
        item,
        count,
        damage,
        int(x * 32),     
        int(y * 32),     
        int(z * 32), 
        rotation,
        pitch,
        roll
    )

    return bytes([packet_id]) + payload

def buildUpdateHealth(health):
    packet_id = 0x08

    payload = struct.pack(
        ">h",
        health
    )

    return bytes([packet_id]) + payload

def buildEntityStatus(eid, status):
    packet_id = 0x26

    # Possible values: 2 (entity hurt), 3 (entity dead?), 4, 5
    payload = struct.pack(
        ">iB",
        eid,
        status
    )

    return bytes([packet_id]) + payload

def buildRespawn(world = 0):
    packet_id = 0x09

    payload = struct.pack(
        ">B",
        world
    )

    return bytes([packet_id]) + payload

def buildEntityVelocity(eid, x, y, z):
    packet_id = 0x1c
    payload = struct.pack(
        ">ihhh",
        eid,
        int(x),
        int(y),
        int(z)
    )

    return bytes([packet_id]) + payload

def buildSetSlot(window, slot, iiD, count, uses):
    packet_id = 0x67
    payload = struct.pack(
        ">bhh",
        window,
        slot,
        iiD
    )

    if iiD != -1:
        payload += struct.pack(
            ">bh",
            count,
            uses
        )

    return bytes([packet_id]) + payload

def buildCollectItem(iEID, pEID):
    packet_id = 0x16
    payload = struct.pack(
        ">ii",
        iEID,
        pEID
    )

    return bytes([packet_id]) + payload

def broadCast(packet, exclude=None):
    with players_lock:
        targets = list(onlinePlayers.items())

    for s, p in targets:
        if s is exclude:
            continue
        try:
            s.sendall(packet)
        except OSError:
            pass

def dealPlayerDamage(p, dmg):
    p["health"] -= dmg
    getSocketByData(p).sendall(buildUpdateHealth(p["health"]))
    broadCast(buildEntityStatus(p["EID"], 2))
    broadCast(buildAnimation(p["EID"], 2))

def createPlayer(sock, eid, username):
    if onlinePlayers[sock]["zombie"] == True:
        broadCast(buildMobSpawn(eid, 54, 5, 66, 5, 0, 0), sock)
    else:
        broadCast(buildNamedEntitySpawn(eid, f"{playerColors.get(username, '')}{username}", 5, 66, 5, 0, 0), sock)

        broadCast(buildEntityEquipment(eid, 0, -1, 0), sock)
        broadCast(buildEntityEquipment(eid, 1, -1, 0), sock)
        broadCast(buildEntityEquipment(eid, 2, -1, 0), sock)
        broadCast(buildEntityEquipment(eid, 3, -1, 0), sock)
        broadCast(buildEntityEquipment(eid, 4, -1, 0), sock)

    # headSlot = getSlot(onlinePlayers[sock], 5)
    # bodySlot = getSlot(onlinePlayers[sock], 6)
    # leggSlot = getSlot(onlinePlayers[sock], 7)
    # feetSlot = getSlot(onlinePlayers[sock], 8)
    # handSlot = getSlot(onlinePlayers[sock], onlinePlayers[sock]["currentSlot"])

    # broadCast(buildEntityEquipment(eid, 0, handSlot[0], handSlot[2]), sock)
    # broadCast(buildEntityEquipment(eid, 1, headSlot[0], headSlot[2]), sock)
    # broadCast(buildEntityEquipment(eid, 2, bodySlot[0], bodySlot[2]), sock)
    # broadCast(buildEntityEquipment(eid, 3, leggSlot[0], leggSlot[2]), sock)
    # broadCast(buildEntityEquipment(eid, 4, feetSlot[0], feetSlot[2]), sock)

def addEntity(eid, type, x, y, z, yaw = 0, pitch = 0, health = 20, item = False): # -1 -> Item
    entitys[eid] = {
        "type": type,
        "x": x, "y": y, "z": z,
        "yaw": yaw, "pitch": pitch,
        "health": health, "item": item
    }
    if not item:
        broadCast(buildMobSpawn(eid, type, x, y, z, yaw, pitch))
    return entitys[eid]

def checkForItemPickup(x, y, z):
    items = {}
    for eid, entity in entitys.items():
        if not entity["item"]:
            continue
        _x, _y, _z = entity["x"], entity["y"], entity["z"]
        distance = math.sqrt((x-_x)**2 + (y-_y)**2 + (z-_z)**2)
        if distance <= 1.425:
            items[eid] = entity["type"]
    return items

def badApple():
    with open("frames_16x16.json") as f:
        frames = json.load(f)
    print(len(frames), "frames")

    H = len(frames[0])
    WHITE, BLACK = 42, 49
    FRAME_DELAY = 4 / (30)
    startx, starty, z = 0, 65, 14

    prev = None
    t0 = time.time()
    for i, frame in enumerate(frames):
        for y, row in enumerate(frame):
            wy = starty + (H - 1 - y)          # flip vertically
            prev_row = prev[y] if prev else None
            for x, px in enumerate(row):
                if prev_row is not None and prev_row[x] == px:
                    continue                    # unchanged, skip
                block = WHITE if px else BLACK
                if setBlock(startx + x, wy, z, block) != 0:
                    broadCast(buildBlockChange(startx + x, wy, z, block, 0))
        prev = frame

        # sleep until the absolute deadline for the next frame
        delay = t0 + (i + 1) * FRAME_DELAY - time.time()
        if delay > 0:
            time.sleep(delay)

def handle_packet(sock, packet_id):
    global EID
    global onlinePlayers

    p = onlinePlayers.get(sock)  # None until the login packet registers them
    username = p["username"] if p else None

    if packet_id == 0xff:
        return "disconnect"
    
    if packet_id == 0x00:
        return bytes([0x00])
    
    if packet_id == 0x01:
        log("Received Login")

        protocolVersion = read_int(sock)
        username = read_string16(sock)
        mapSeed = read_long(sock)
        dimension = read_byte(sock)

        log(f"{username} is logging into the server")

        eid = EID
        EID += 1
        
        # Load world
        response = buildLoginResponse(eid)
        sock.sendall(response)
        for (cx, cz), c in chunks.items():
            sock.sendall(buildPreChunk(cx, cz))
            sock.sendall(buildMapChunk(cx, cz, c))
        sock.sendall(buildSpawnPosition())
        sock.sendall(buildPlayerPositionAndLook())

        # Setup player
        with players_lock:
            if sock in onlinePlayers or any(p["username"] == username for p in onlinePlayers.values()):
                return "disconnect"

            onlinePlayers[sock] = {
                "username": username,
                "x": 5, "y": 66, "z": 5,
                "yaw": 0, "pitch": 0, "EID": eid,
                "zombie": False, "health": 20, 
                "inv": newInv(), "currentSlot": 36
            }

        # Send player model to all online players
        createPlayer(sock, eid, username)

        # Load unloaded players for self.
        with players_lock:
            others = [o for s, o in onlinePlayers.items() if s is not sock]
        for o in others:
            _x           = o["x"]
            _y           = o["y"]
            _z           = o["z"]
            _yaw         = o["yaw"]
            _pitch       = o["pitch"]
            _username    = o["username"]
            _EID         = o["EID"]

            if o["zombie"] == True:
                sock.sendall(buildMobSpawn(_EID, 54, _x, _y, _z, _yaw, _pitch))
            else:
                sock.sendall(buildNamedEntitySpawn(_EID, f"{playerColors.get(_username, '')}{_username}", _x, _y, _z, _yaw, _pitch))

                broadCast(buildEntityEquipment(_EID, 0, -1, 0), sock)
                broadCast(buildEntityEquipment(_EID, 1, -1, 0), sock)
                broadCast(buildEntityEquipment(_EID, 2, -1, 0), sock)
                broadCast(buildEntityEquipment(_EID, 3, -1, 0), sock)
                broadCast(buildEntityEquipment(_EID, 4, -1, 0), sock)
            # headSlot = getSlot(o, 5)
            # bodySlot = getSlot(o, 6)
            # leggSlot = getSlot(o, 7)
            # feetSlot = getSlot(o, 8)
            # handSlot = getSlot(o, o["currentSlot"])

            # broadCast(buildEntityEquipment(_EID, 0, handSlot[0], handSlot[2]), sock)
            # broadCast(buildEntityEquipment(_EID, 1, headSlot[0], headSlot[2]), sock)
            # broadCast(buildEntityEquipment(_EID, 2, bodySlot[0], bodySlot[2]), sock)
            # broadCast(buildEntityEquipment(_EID, 3, leggSlot[0], leggSlot[2]), sock)
            # broadCast(buildEntityEquipment(_EID, 4, feetSlot[0], feetSlot[2]), sock)

        broadCast(struct.pack(">B", 0x03) + write_string16(f"§3{username} joined the server!")) # Broad cust join message

        return None
    
    if packet_id == 0x02:
        log("Received handshake")
        username = read_string16(sock)
        return buildHandshakeResponse()

    if p is None:
        return "disconnect"
    
    # Chat
    if packet_id == 0x03:
        message = read_string16(sock)
        
        log(f"Chat Message: @{username}: {message}")

        if message.startswith("/"):
            eid     = p["EID"]
            _x      = p["x"]
            _y      = p["y"]
            _z      = p["z"]
            _yaw    = p["yaw"]
            _pitch  = p["pitch"]

            if message == "/zombie":
                if p is None:
                    return "disconect"
                
                broadCast(buildDestroyEntity(eid), sock)
                
                # if p["zombie"] == True:
                #     broadCast(buildNamedEntitySpawn(eid, f"{playerColors.get(username, '')}{username}", _x, _y, _z, _yaw, _pitch), sock)
                # else:
                #     broadCast(buildMobSpawn(eid, 54, _x, _y, _z, _yaw, _pitch), sock)

                # broadCast(buildEntityEquipment(eid, 0, p[], 0), sock)
                # broadCast(buildEntityEquipment(eid, 1, -1, 0), sock)
                # broadCast(buildEntityEquipment(eid, 2, -1, 0), sock)
                # broadCast(buildEntityEquipment(eid, 3, -1, 0), sock)
                # broadCast(buildEntityEquipment(eid, 4, -1, 0), sock)
                p["zombie"] = not p["zombie"]

                createPlayer(sock, eid, username)

            if message == "/explosion":
                broadCast(buildExplosion(_x, _y, _z))

            if message.startswith("/msg"):
                args = message.split(" ")

                if len(args) < 3:
                    sock.sendall(struct.pack(">B", packet_id) + write_string16("§4 Error: Please Specify a player & a message to send."))
                    return None
                
                target  = args[1]
                msg = " ".join(args[2:])
                s, d    = getPlayerByUsername(target)

                if s is None or d is None:
                    sock.sendall(struct.pack(">B", packet_id) + write_string16("§4 Error: Please Specify an online player."))
                    return None
                
                if target != " " and msg != " ":
                    pack = struct.pack(">B", packet_id) + write_string16(f"§5 [@{username}§6 -> §5@{target}]§r: {msg}")

                    sock.sendall(pack)
                    s.sendall(pack)

            if message == "/list":
                oPList = []
                for sock, data in onlinePlayers.items():
                    oPList.append(f"@{playerColors.get(data["username"], '')}{data["username"]}§r")
                sock.sendall(struct.pack(">B", packet_id) + write_string16(f"| Online Players ({len(oPList)}) | {" ".join(oPList)}"))

            if message == "/launch":
                broadCast(buildEntityVelocity(p["EID"], 0, 2000, 0))

            if message.startswith("/give"):
                args = message.split(" ")

                if len(args) < 3:
                    sock.sendall(struct.pack(">B", packet_id) + write_string16("§4 Error: Please Specify an item id & count."))
                    return None

                item = int(args[1])
                if (item not in itemIds) and (item not in blockIds):
                    sock.sendall(struct.pack(">B", packet_id) + write_string16(f"§4 Error: Item with id {item} does not exist."))
                    return None

                count = int(args[2])

                emptySlot = getEmptyInvSlot(p)
                if emptySlot != None:
                    setInv(p, emptySlot, item , count, 0)
                    sock.sendall(buildSetSlot(0, emptySlot, item, count, 0))
                    sock.sendall(buildCollectItem(0, p["EID"])) #animation
                    return None

                sock.sendall(struct.pack(">B", packet_id) + write_string16(f"§4!! Inventory Full !!!"))
            if message == "/badApple":
                threading.Thread(target=badApple, daemon=True).start()
                return None

            return None
        
        message = f"@{playerColors.get(username, '')}{username}§r: {message}"
        broadCast(struct.pack(">B", packet_id) + write_string16(message))
        return None
    
    if packet_id == 0x0A:
        onGround = read_bool(sock)
        return None
    
    if packet_id == 0x0B:
        x = read_double(sock)
        y = read_double(sock)
        stance = read_double(sock)
        z = read_double(sock)
        onGround = read_bool(sock)

        p["x"] = x
        p["y"] = y
        p["z"] = z

        if y < 0:
            dealPlayerDamage(p, 3)

        broadCast(buildEntityTeleport(p["EID"], x, y, z, p["yaw"], p["pitch"]), sock)

        itemsCanBePicked = checkForItemPickup(x, y, z)

        if itemsCanBePicked == {}:
            return None
        
        for eid, id in itemsCanBePicked.items():
            eIS = getEmptyInvSlot(p, id)
            if eIS is None:
                return None
            
            if p["inv"][eIS][0] == id:
                p["inv"][eIS][1] += 1 # TO-DO NEED TO CHANGE TO ITEM COUNT!
            else:
                p["inv"][eIS] = [id, 1, 0]
            entitys.pop(eid, None)
            sock.sendall(buildSetSlot(0, eIS, id, p["inv"][eIS][1], 0)) # add item into inv
            broadCast(buildCollectItem(eid, p["EID"])) #animation
            broadCast(buildDestroyEntity(eid)) # delete entity

        return None
    
    if packet_id == 0x0C:
        yaw = read_float(sock)
        pitch = read_float(sock)
        onGround = read_bool(sock)

        p["yaw"] = yaw
        p["pitch"] = pitch

        if p["y"] < 0:
            dealPlayerDamage(p, 3)

        broadCast(buildEntityTeleport(p["EID"], p["x"], p["y"], p["z"], yaw, pitch), sock)

        return None

    if packet_id == 0x0D:
        x = read_double(sock)
        y = read_double(sock)
        stance = read_double(sock)
        z = read_double(sock)
        yaw = read_float(sock)
        pitch = read_float(sock)
        onGround = read_bool(sock)

        p["x"] = x
        p["y"] = y
        p["z"] = z
        p["yaw"] = yaw
        p["pitch"] = pitch

        if y < 0:
            dealPlayerDamage(p, 3)

        broadCast(buildEntityTeleport(p["EID"], x, y, z, yaw, pitch), sock)

        return None

    if packet_id == 0x12:
        id = read_int(sock)
        animate = read_byte(sock)
        if onlinePlayers[sock]["zombie"] == False:
            broadCast(buildAnimation(onlinePlayers[sock]["EID"], animate), sock)
        return None

    if packet_id == 0x13:
        id = read_int(sock)
        state = read_byte(sock)
        if state == 1: state = 104
        if state == 2: state = 105
        if state == 3: state = 3

        if onlinePlayers[sock]["zombie"] == False:
            broadCast(buildAnimation(onlinePlayers[sock]["EID"], state))
        return None

    if packet_id == 0x0e:
        status  = read_byte(sock)
        x       = read_int(sock)
        y       = read_byte(sock)
        z       = read_int(sock)
        face    = read_byte(sock)
        blockId = getBlock(x, y, z)

        if status == 2 or (blockId in instaBreakBlocks and status == 0):
            #sock.sendall(buildExplosion(x,y,z))
            if setBlock(x, y, z, 0) != 0:
                broadCast(buildBlockChange(x,y,z,0,0))
                eid = EID
                EID += 1
                motion_x = random.random() * 0.2 - 0.1   # -0.1 .. 0.1
                motion_y = 0.2
                motion_z = random.random() * 0.2 - 0.1
                addEntity(eid, blockId, x, y, z, 0, 0, 20, [blockId, 0, 1])
                broadCast(buildPickupSpawn(
                    eid, blockId, 1, 1, x, y + 1, z, 0, 0, 0
                    # int(motion_x * 128),   # -12 .. 12
                    # int(motion_y * 128),   # always 25
                    # int(motion_z * 128),   # -12 .. 12
                ))

            #sock.sendall(buildBlockChange(x,y,z,0,0))
        return None

    if packet_id == 0x07:
        user    = read_int(sock)
        target  = read_int(sock)
        lclick  = read_bool(sock)

        px = p["x"]
        pz = p["z"]
        entity, data, eType = getEntityByEID(target)

        tx = data["x"]
        tz = data["z"]

        # if px - tx < 1: vx = -1
        # elif px-tx > 1: vx = +1
        # else:           vx = 0

        # if pz - tz < 1: vz = -1
        # elif pz-tz > 1: vz = +1
        # else:           vz = 0

        dx = tx - px
        dz = tz - pz
        dist = math.hypot(dx, dz) or 1.0
        strength = 5000
        vx = int(dx / dist * strength)
        vz = int(dz / dist * strength)

        if lclick:
            if eType == "player":
                broadCast(buildEntityVelocity(data["EID"], vx, 1000, vx))
                if data["health"] <= 0:
                    broadCast(buildEntityStatus(data["EID"], 3))
                    broadCast(buildDestroyEntity(data["EID"]), entity)
                    data["inv"] = newInv()
                else:
                    dealPlayerDamage(data, 1)
            else:
                data["health"] -= 1
                broadCast(buildEntityVelocity(entity, vx, 1000, vz))
                if data["health"] <= 0:
                    broadCast(buildEntityStatus(entity, 3))
                    broadCast(buildDestroyEntity(entity))
                    data["inv"] = newInv()
                else:
                    broadCast(buildEntityStatus(entity, 2))
                    broadCast(buildAnimation(entity, 2))

        return None

    if packet_id == 0x09:
        p["x"] = 5
        p["y"] = 66
        p["z"] = 6
        p["yaw"] = 0
        p["pitch"] = 0
        p["health"] = 20

        createPlayer(sock, p["EID"], p["username"])
        sock.sendall(buildRespawn())               
        return None

    if packet_id == 0x0f: # Place block
        x           = read_int(sock)
        y           = read_byte(sock)
        z           = read_int(sock)
        direction   = read_byte(sock)
        id          = read_short(sock)

        if id == -1: # Hand
            return None
        
        if x == -1 and y == -1 and z == -1 and direction == -1:
            # Need to make some other shit, like bow eat etc
            return None
        
        ammount = read_byte(sock)
        damage  = read_short(sock)
        cs = p["currentSlot"]

        oy, ox, oz = 0, 0 ,0

        if direction == 1: oy = -1
        if direction == 1: oy = +1
        if direction == 2: oz = -1
        if direction == 3: oz = +1
        if direction == 4: ox = -1
        if direction == 5: ox = +1

        x += ox
        y += oy
        z += oz

        if isInPlayer(x, y, z):
            broadCast(buildSetSlot(0, cs, p["inv"][cs][0], p["inv"][cs][1] ,p["inv"][cs][2])) # Regive the item.
            sock.sendall(buildBlockChange(x, y, z, getBlock(x, y, z), 0)) # Resset the block.
            return None
        
        if setBlock(x, y, z, id) !=0:
            if removeOne(p["inv"], cs) == 1:
                broadCast(buildSetSlot(0, cs, -1, 0 ,0))
                broadCast(buildEntityEquipment(p["EID"], 0, -1, 0), sock)
            
            broadCast(buildBlockChange(x, y, z, id, 0))

        return None

    if packet_id == 0x66: # Slot click.
        windowId    = read_byte(sock)
        slot        = read_short(sock)
        rC          = read_byte(sock)
        aN          = read_short(sock)
        shift       = read_bool(sock)
        iiD         = read_short(sock)
        if iiD == -1:
            count = 0
            damage = 0
        else:
            count = read_byte(sock)
            damage = read_short(sock)

        ci = p["inv"][45][0]
        cc = p["inv"][45][1]
        cd = p["inv"][45][2]

        if (windowId == 0 or windowId == -1) and rC != 1 and shift != 1:
            if p["inv"][slot][0] == p["inv"][45][0]:
                p["inv"][slot][1] += p["inv"][45][1]
                p["inv"][45] = [-1, 0, 0]
                # add em tgether
            else:
                p["inv"][slot] = [ci, cc, cd]
                p["inv"][45] = [iiD, count, damage]
            sock.sendall(buildSetSlot(0, slot, p["inv"][slot][0], p["inv"][slot][1], p["inv"][slot][2]))
            sock.sendall(buildSetSlot(-1, -1, p["inv"][45][0], p["inv"][45][1], p["inv"][45][2]))
            

        return None 
    
    if packet_id == 0x65:
        return None

    if packet_id == 0x10:
        slotId = read_short(sock)
        slotId += 36
        p["currentSlot"] = slotId
        broadCast(buildEntityEquipment(p["EID"], 0, p["inv"][slotId][0], 0), sock)
        return None

    log(f"Unknown packet id: {hex(packet_id)}")
    sock.shutdown(socket.SHUT_WR)

def handle_client(c, addr):
    try:
        t = 0
        while True:
            try:
                packet_id = read_byte(c)
                result = handle_packet(c, packet_id)

                if result == "disconnect":
                    break

                if result is not None:
                    c.sendall(result)
                if t == 20:
                    c.sendall(bytes([0x00]))
                    t = 1
                t +=1
            except ConnectionError:
                break
            except Exception as e:
                log(f"Error: {e}")
                # if e == "Client disconnected":
                #     c.close()
                # pass
    finally:
        player = onlinePlayers.get(c)
        if player is not None:
            broadCast(buildDestroyEntity(player["EID"]))
            broadCast(struct.pack(">B", 0x03) + write_string16(f"§3{player["username"]} left the server!"))
            with players_lock:
                onlinePlayers.pop(c, None)
        c.close()

def sLoop():
    pass

def main():
    #serverLoop = threading.Thread(target=sLoop, daemon=True)
    while True:
        c, addr = s.accept()
        t = threading.Thread(target=handle_client, args=(c, addr), daemon=True)
        t.start()

main()