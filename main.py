#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NTHU Life Simulator 3D
======================
A 3D survival / life-simulation game for international students at NTHU
(National Tsing Hua University, Hsinchu), drawn in real 3D with Ursina (Panda3D).

Run:
    pip install -r requirements.txt
    python main.py
It opens with the main menu: Start (a new game) or Load a saved game.

The code lives in two packages:

  nthu/ - the game itself, one topic per file
    config / data / strings / i18n .... constants, places, every sentence of the game
    sim.py + sim_*.py ................. the rules: time, stress, money, quests, exams, clubs, friends, hospital,
                                        the computer game in your room (sim_arcade.py)
    world / paths / bus / traffic ..... the map, path finding, buses, traffic lights
    interiors / interact / place ...... building interiors, the E key, trips, doors
    npcs / vehicles / dogs / friends3d  who walks, rides and stands where
    activities / ride / rig / camera .. the short scenes, the bike and bus rides, posed people, the camera state
  nthu3d/ - everything you see and touch (Ursina)
    app.py ............................ the window and the main loop
    render_world / render_interior .... the campus and the rooms (merged meshes), sunlight, shadows
    sky ............................... the sky: clouds (by the weather), sun, moon and stars
    hsin / service1 / fengyun / eecs /  the buildings after photos (walls: what they share)
    gen2 / gen3 / gen4 / xcb / shuimu /
    physics / delta / gym / library /
    bigcity / hospital / chunghwa / sukiya /
    nanda / nia / lake
    trees / bed ....................... the conifers / pillows, and blankets that lie over whoever sleeps under them
    people / humans ................... who is where and in which pose / their realistic bodies (nthu3d/assets: models
                                        and pictures made from MakeHuman's public-domain data)
    dogs3d / buses / weather / batch .. the dogs' poses, buses, rain, and the boxes, balls, bars and wheels that move
    mainmenu .......................... the main menu: what you see when the game opens (Start, Load a saved game)
    ui / uimap / panel / controls ..... HUD, name tags, dialogs, map, menu panel, keyboard and mouse
    fonts ............................. the fonts, each loaded once; Chinese characters
    arcade / mirror ................... the computer game on the screen / mirrors: you in them (looks, clothes, hair:
                                        nthu/wardrobe.py), what they reflect
    settings .......................... Settings: How to play (the in-game guide), display mode, mouse sensitivity,
                                        key bindings

Goal: survive one 21-day semester - three weeks of classes (the length, the exam days and how much there is to study
are set in nthu/config.py). Day 1 is a Saturday: the weekend is for the 5 starting quests (the ARC residence
card MUST be done before day 3 or you are deported), and classes start on Monday, day 3.  Keep Stamina and Stress
under control (at 100 stress you collapse: 2 days in the hospital for 7,000 NTD; before something that would use up
your last stamina the game asks first), make friends (the higher your friend level the better group study works,
and friends lend money when you are broke), join a club, pet the stray dogs, and pass Midterm 1 (day 7), Midterm 2
(day 14) and the Final (day 21) - the three Fridays - in every course you take.  Each course has its own study
points (its quiz subject at a desk, its classes in its building at the hours of your weekly timetable; Physical
Education: running during PE class) and its own exam scores: one session of study per course before each exam is
enough to pass, two make an A.  Day 21 begins with the Final, and then the semester is over: every course gets the
average of its exams + a random 0-5 points, then its NTHU letter grade and grade points (4.3 scale), and you get your
GPA and a title.  Quest 6: pass every course (C- = 60 or better).

The world is three separate maps - GuangFu campus, outside the campus (the Outside School stop) and Nanda.  Only the
map you are on is there (past its edges the world fades into mist); the bus (GuangFu Campus - Outside School - Nanda) takes
you from one map to another, through the mist.

Controls (first-person view; you roam freely on the map you are on).  These are the default keys: every player can
change them, and the mouse sensitivity, in Settings (ESC) -> Change keys; they are saved in
%APPDATA%/NTHU Life Simulator/settings.json.
  W A S D .................. walk (Shift = run - during PE class it trains you for PE; on a Ubike you ride);
                             move the mouse = look around
  Space .................... jump (while travelling: skip the trip)
  Ctrl ..................... sit down (on the bench / pew in front of you, else on the ground) / stand up
  E ........................ interact: enter / leave a building (stand at its door), use a desk, bed,
                             counter or computer inside, talk to a friend, pet a dog, rent / return a Ubike,
                             take the bus at a shelter
  F ........................ open your friends list (friend levels, loans, "The Popular One" progress)
  T ........................ your timetable (after Quest 1): a class counts only when you take your seat in time;
                             running counts for PE only during PE class
  M ........................ show / hide the menu panel on the right (day, stats, quests, actions, log)
  Tab ...................... open / close the big map
  Left click ............... a building, its name tag or a place on the map: its way is drawn (pink - along the
                             sidewalks, crossing roads at the zebra crossings) and you
                             walk there yourself (a click never moves you);
                             click the same place again to hide it
                             (with the menu or the map open: drag with the left button to look around)
  Mouse wheel .............. zoom (field of view)
  ESC ...................... Settings (How to play: a guide to everything in the game; save / load the game:
                             3 slots + an autosave every morning) / close
                             0-9 ... quiz cheat code
  any key / click .......... skip a short scene (studying, eating, sleeping ...)

"Play games to relax" at the computer in your dorm room starts Blue Magpie: Space (the jump key) / W / Up / a click
flap, Esc stops.  Fly the magpie between the stacks of textbooks; of up to 3 tries the best decides how much stress
the 2 hours of gaming take away.
"""
import sys

from nthu3d.app import App3D


def main():
    App3D().run()


if __name__ == "__main__":
    sys.exit(main())
