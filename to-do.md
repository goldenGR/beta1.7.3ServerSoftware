
- fix zombie bug
- add when receive 0x15 -> respond with 0x15
- fix kicking bug
- add 0x66 & 0xf packet approval
- add, add invetory packet
- add inv items

-- Notes --
- set slot (0x67) - sends 1 slot, this is for updates (ex. move item in inv, /give command etc)
- window items (0x68) - sends whole inv, this is for when opening an inventory such as chest

later
- add entities
- add pickup items (0x16 pakcet + add inventory + (if needed) deleteEntity)
