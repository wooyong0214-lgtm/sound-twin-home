# Sound Home 디지털 트윈 맵 (Minecraft 1.21.8). make_datapack.py 가 만든 파일이다.
# 집 기준점 32 -60 32. house.py 와 같은 좌표로 집을 처음 상태(표시등 꺼짐)로 다시 짓는다.
gamerule doDaylightCycle false
gamerule doWeatherCycle false
gamerule doMobSpawning false
gamerule doFireTick false
gamerule keepInventory true
gamerule announceAdvancements false
gamerule spawnRadius 0
time set 6000
weather clear
setworldspawn 40 -49 22 0
fill 29 -60 29 51 -48 55 minecraft:air
fill 29 -61 29 51 -61 55 minecraft:grass_block
fill 32 -60 32 48 -60 48 minecraft:oak_planks
fill 32 -59 32 48 -56 48 minecraft:stone_bricks
fill 33 -59 33 47 -56 47 minecraft:air
fill 40 -59 33 40 -56 47 minecraft:stone_bricks
fill 33 -59 40 47 -56 40 minecraft:stone_bricks
fill 40 -59 36 40 -58 36 minecraft:air
fill 40 -59 44 40 -58 44 minecraft:air
fill 36 -59 40 36 -58 40 minecraft:air
fill 44 -59 40 44 -58 40 minecraft:air
fill 36 -59 32 36 -58 32 minecraft:air
fill 34 -58 32 34 -57 32 minecraft:glass
fill 34 -58 48 34 -57 48 minecraft:glass
fill 38 -58 32 38 -57 32 minecraft:glass
fill 38 -58 48 38 -57 48 minecraft:glass
fill 42 -58 32 42 -57 32 minecraft:glass
fill 42 -58 48 42 -57 48 minecraft:glass
fill 46 -58 32 46 -57 32 minecraft:glass
fill 46 -58 48 46 -57 48 minecraft:glass
fill 32 -58 34 32 -57 34 minecraft:glass
fill 48 -58 34 48 -57 34 minecraft:glass
fill 32 -58 38 32 -57 38 minecraft:glass
fill 48 -58 38 48 -57 38 minecraft:glass
fill 32 -58 42 32 -57 42 minecraft:glass
fill 48 -58 42 48 -57 42 minecraft:glass
fill 32 -58 46 32 -57 46 minecraft:glass
fill 48 -58 46 48 -57 46 minecraft:glass
fill 32 -55 32 48 -55 48 minecraft:glass
fill 35 -60 35 37 -60 37 minecraft:white_wool
setblock 36 -56 36 minecraft:glowstone
fill 36 -59 36 36 -58 36 minecraft:air
fill 43 -60 35 45 -60 37 minecraft:white_wool
setblock 44 -56 36 minecraft:glowstone
fill 44 -59 36 44 -58 36 minecraft:air
fill 35 -60 43 37 -60 45 minecraft:white_wool
setblock 36 -56 44 minecraft:glowstone
fill 36 -59 44 36 -58 44 minecraft:air
fill 43 -60 43 45 -60 45 minecraft:white_wool
setblock 44 -56 44 minecraft:glowstone
fill 44 -59 44 44 -58 44 minecraft:air
fill 32 -61 51 32 -61 51 minecraft:light_gray_wool
fill 32 -60 51 32 -48 51 minecraft:air
fill 34 -61 51 34 -61 51 minecraft:light_gray_wool
fill 34 -60 51 34 -48 51 minecraft:air
fill 36 -61 51 36 -61 51 minecraft:light_gray_wool
fill 36 -60 51 36 -48 51 minecraft:air
fill 38 -61 51 38 -61 51 minecraft:light_gray_wool
fill 38 -60 51 38 -48 51 minecraft:air
fill 40 -61 51 40 -61 51 minecraft:light_gray_wool
fill 40 -60 51 40 -48 51 minecraft:air
fill 42 -61 51 42 -61 51 minecraft:light_gray_wool
fill 42 -60 51 42 -48 51 minecraft:air
fill 44 -61 51 44 -61 51 minecraft:light_gray_wool
fill 44 -60 51 44 -48 51 minecraft:air
fill 46 -61 51 46 -61 51 minecraft:light_gray_wool
fill 46 -60 51 46 -48 51 minecraft:air
fill 48 -61 51 48 -61 51 minecraft:light_gray_wool
fill 48 -60 51 48 -48 51 minecraft:air
fill 50 -61 51 50 -61 51 minecraft:light_gray_wool
fill 50 -60 51 50 -48 51 minecraft:air
fill 32 -61 51 32 -61 51 minecraft:red_wool
fill 32 -60 51 32 -48 51 minecraft:air
fill 34 -61 51 34 -61 51 minecraft:red_wool
fill 34 -60 51 34 -48 51 minecraft:air
fill 36 -61 51 36 -61 51 minecraft:yellow_wool
fill 36 -60 51 36 -48 51 minecraft:air
fill 38 -61 51 38 -61 51 minecraft:yellow_wool
fill 38 -60 51 38 -48 51 minecraft:air
fill 40 -61 51 40 -61 51 minecraft:yellow_wool
fill 40 -60 51 40 -48 51 minecraft:air
fill 42 -61 51 42 -61 51 minecraft:yellow_wool
fill 42 -60 51 42 -48 51 minecraft:air
fill 44 -61 51 44 -61 51 minecraft:lime_wool
fill 44 -60 51 44 -48 51 minecraft:air
fill 46 -61 51 46 -61 51 minecraft:lime_wool
fill 46 -60 51 46 -48 51 minecraft:air
fill 48 -61 51 48 -61 51 minecraft:lime_wool
fill 48 -60 51 48 -48 51 minecraft:air
fill 50 -61 51 50 -61 51 minecraft:lime_wool
fill 50 -60 51 50 -48 51 minecraft:air
setblock 36 -54 34 minecraft:oak_sign[rotation=8]{front_text:{messages:["현관","Entrance","",""]},is_waxed:1b}
setblock 44 -54 34 minecraft:oak_sign[rotation=8]{front_text:{messages:["거실","Living room","",""]},is_waxed:1b}
setblock 36 -54 42 minecraft:oak_sign[rotation=8]{front_text:{messages:["주방","Kitchen","",""]},is_waxed:1b}
setblock 44 -54 42 minecraft:oak_sign[rotation=8]{front_text:{messages:["침실","Bedroom","",""]},is_waxed:1b}
setblock 32 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["화재경보","긴급","fire_alarm","x=32"]},is_waxed:1b}
setblock 34 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["유리 깨짐","긴급","glass_break","x=34"]},is_waxed:1b}
setblock 36 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["초인종","중요","doorbell","x=36"]},is_waxed:1b}
setblock 38 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["노크","중요","knock","x=38"]},is_waxed:1b}
setblock 40 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["아기 울음","중요","baby_cry","x=40"]},is_waxed:1b}
setblock 42 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["전화벨","중요","phone","x=42"]},is_waxed:1b}
setblock 44 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["주전자","생활","kettle","x=44"]},is_waxed:1b}
setblock 46 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["전자레인지","생활","microwave","x=46"]},is_waxed:1b}
setblock 48 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["가전 알림음","생활","beep","x=48"]},is_waxed:1b}
setblock 50 -60 52 minecraft:oak_sign[rotation=0]{front_text:{messages:["물 틀어둠","생활","water_tap","x=50"]},is_waxed:1b}
fill 37 -50 20 43 -50 24 minecraft:stone_bricks
fill 37 -49 20 37 -49 24 minecraft:glass
fill 43 -49 20 43 -49 24 minecraft:glass
fill 37 -49 20 43 -49 20 minecraft:glass
fill 37 -49 24 38 -49 24 minecraft:glass
fill 42 -49 24 43 -49 24 minecraft:glass
fill 40 -60 22 40 -51 22 minecraft:stone_bricks
setblock 39 -49 24 minecraft:oak_sign[rotation=8]{front_text:{messages:["Sound Home","디지털 트윈","기준점 32 -60 32","남쪽이 집"]},is_waxed:1b}
tellraw @a {"text":"[Sound Home] 집을 다시 지었습니다. 좌표 안내: /function soundhome:info"}
