# Player structure

import socket


{
    socket:
        {
            "username": "username",
            "x": 1,
            "y": 1,
            "z": 1,
            "yaw": 0,
            "pitch": 0,
            "EID": 0,
            "zombie": False,
            "health": 0-20,
            "inv": {"slot":[id, "count", "dmg"]}, # 1-44: slots, 45: mouse cursor
            "currentSlot": 36
        }
}

# Entity structure 
{
    "EID":{
        "type": id, # Entity id for item == None, -1 for item != None
        "x": 1,
        "y": 1,
        "z": 1,
        "yaw": 0,
        "pitch": 0,
        "health": 0,
        "item": [] # None for normal entites, [itemID, count, damage]
    }
}

# Need refactor