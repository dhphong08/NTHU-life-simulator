"""NTHU Life Simulator 3D - everything you see and touch, drawn with Ursina (Panda3D).  Run it with:  python main.py

The game rules and the map data are not here: they are imported from the package `nthu`, unchanged.
This package was ported, step by step, from the game's first renderer (pygame, since removed):
    1. outdoor world + first-person walking
    2. building interiors, the E key, sitting, the dialogs
    3. moving things: pedestrians, buses (and riding one), Ubikes (and riding one), dogs, rain and wind
    4. people posed with the skeleton (rig): riders, bus passengers, the short action scenes
    5. the rest of the UI: menu panel (M), map (Tab), name tags, friends list (F), the way to a clicked place, GAME OVER
"""
