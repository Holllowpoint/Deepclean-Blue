# Deepclean Blue

**A Caribbean ocean-pollution educational game** — built with Python + Pygame.

> *"Play as a small fish, dodge pollution, clean the sea, and earn real-world mission points."*

---
## INDIVIDUALS INVOLVED
Team Name: Raven Coders

Shane Edwards, Omar Grant - Coach

Jamie Grant - Captain

My-Kayla Edwards

Karlus Hall

Keneila Bernard


## 📖 What the Project Is

**Deepclean Blue** is a Python/Pygame prototype game that puts the player **inside the ocean** as a small fish. You swim through a polluted Caribbean sea filled with plastic, oil, and garbage — and you must avoid the pollution while collecting "clean-up" items to earn points and unlock new ocean regions.

The game is designed to **educate and inspire action** about marine pollution in Jamaica and the Caribbean, while being fun enough for children and beginners to play.

---
## Current Look


**Welcome Screen**
![Current_Look/game-01-welcome-screen.png](Current_Look/game-01-welcome-screen.png)

**Kingston Habour**
![Current_Look/game-02-harbour-play.png](Current_Look/game-02-harbour-play.png)

**Plastic Bag Info**
![game-03-plastic-bag-education.png](Current_Look/game-03-plastic-bag-education.png)

**Plastic Bottle Info**
![game-04-plastic-bottle-education.png](Current_Look/game-04-plastic-bottle-education.png)

**Coral Reef**
![game-05-coral-reef.png](Current_Look/game-05-coral-reef.png)

**Next World Portal**
![game-06-ring-structure.png](Current_Look/game-06-ring-structure.png)

**Chasing Shark**
![game-07-shark.png](Current_Look/game-07-shark.png)

**Game Over**
![game-08-game-over.png](Current_Look/game-08-game-over.png)



---
## 🕹️ How It Works

### Gameplay
- **You control a clownfish** that swims through a large, wide ocean world.
- Pollution items appear (plastic bags, bottles, oil slicks, junk, drain runoff).
- **Don't touch pollution** — it damages your health.
- **Eat seaweed food** to heal and regain energy.
- **Sharks chase you** — avoid them or they will bite you.
- Sharks **die when they touch pollution** (a nice eco-twist!).
- Collecting **5 bottles** completes a mission and unlocks the next ocean region.
- The map is **large** with **islands on both sides** (like *Hungry Shark Evolution*).
- **Realistic ocean** background with animated sea creatures, seaweed, dead fish, and bubbles.

### Controls
- **WASD** or **arrow keys** to swim
- **Mouse click** anywhere to make the fish swim toward that spot
- **Space / Enter** to start/pause
- **P** to pause
- **Esc** to quit

### The "Real-World Mission" Mechanic
- Completing a mission (e.g., collecting 5 bottles) gives you a **verification code**.
- In real life, you can log an environmental mission (like organising a beach clean-up).
- You enter that code in the game to verify your mission and unlock the next region.

---

## 🏗️ How It Works (Technical)

- **Language:** Python 3 (using the `pygame` library)
- **File structure:**
  - `Try/deepclean_blue_learning.py` — learning file
  - `Try/deepclean_blue_v1.py` — final working prototype
  - `Try/Assets/` — all game sprites, images, art, and background music.
  - `Try/plan.md` — project plan
  - `README.md` — this file

### Requirements to Run
1. **Python 3.10+** — download from [python.org/downloads](https://www.python.org/downloads/)
2. **Pygame** — install with:
   ```bash
   pip install pygame
   ```
3. **Run the game:**
   ```bash
   cd Try
   python deepclean_blue_v1.py
   ```

*(Note: The game uses the `Assets/` folder to load sprites. Keep the `Try/` folder and all its subfolders together.)*

---

## 🌍 Approach to the Challenge

Our approach was **"inside the ocean" perspective** — instead of playing from a boat or a bird's-eye view, the player swims *as a fish* and sees pollution from within. This makes the problem feel real and personal.

We focused on:
1. **Realism** — using animated sea-life sprites instead of simple shapes.
2. **Caribbean specificity** — Kingston Harbour, coral reefs, mangroves, ship channels, and real Jamaican pollution facts in the collision messages.
3. **Gamification** — missions, points, and region unlocking to motivate players.
4. **Real-world connection** — completing missions in the game encourages players to do real eco-actions.

### Anticipated Solution
The game teaches that:
- Plastic bags look like jellyfish and turtles/snappers swallow them.
- Oil coats fish gills and kills coral reefs.
- Drains overflow with rubbish after heavy rain.
- Mangroves trap rubbish and protect the coast.

Players learn to reduce, reuse, and recycle — and to join real clean-up efforts.

---

## 💰 Marketability & Wider Application

### Marketability
- **Appeal:** Fun, colourful, accessible to all ages (8–16 years old).
- **Platform:** Cross-platform (Windows, macOS, Linux) — runs in any Python environment.
- **Use cases:**
  - School science/environmental projects
  - Community education and awareness
  - Local festivals and clean-up events
  - Scouting and youth groups

### Wider Application
- **Education:** Tool for teaching marine ecology to students.
- **Community:** Can be adapted for local clean-up campaigns.
- **Data collection:** Mission points could be linked to real-world actions (educational, not commercial).
- **Future expansion:** Could become a platform with levels for different Caribbean islands.

---

## 🌱 Relevance to the Caribbean / Jamaica

This project is **specifically designed for the Caribbean region**:
- **Kingston Harbour** — the game's starting zone, named after the real harbour.
- **Coral Reef** — the reef keeps the harbour clean.
- **Mangrove Swamp** — mud flats where rubbish gathers.
- **Ship Channel** — oil and trash from ships.
- **Real facts** are shown when you touch pollution — e.g., plastic bags look like jellyfish, causing turtles to choke.
- The project highlights how garbage dumps near hotels, destroyed swamps, and polluted beaches harm the marine ecosystem and the fish people here eat.

---

## 🤖 Artificial Intelligence Tools Used

**Yes.** The game's sprites and background were created using:
- **AI image generation** for the sea-life characters (clownfish, shark, dolphin, whale, sea turtle, octopus, jellyfish, manta ray)
- **AI-assisted sprite sheet extraction** (vinish Sea Life pack)
- **AI image generation** for the polluted vs. clean Jamaica gallery images
- **Claude and codePilot** was used to help mostly with the code

The game logic were **helped** written by the **human team** — AI was used as a helper, not to replace "all" our coding.

---

## 🔍 Similar Projects (Internet Search)

I searched the web for similar projects. Here are the ones that most closely match ours:

| Project | Link | Similarity |
|---|---|---|
| **Save the Ocean Pygame** (ashramirezzz) | github.com/ashramirezzz/Save-the-Ocean-Pygame | Ocean pollution game, similar mechanics (collect trash, earn points) |
| **Ocean Guardian** (frankiephs) | github.com/frankiephs/OceanGuardianOfficial | Robot fish to reduce ocean pollution, awareness-focused |
| **Guardians of the Ocean** (7th graders, India) | timesofindia.indiatimes.com | Python/Pygame Zero, cleaning up plastic, educational |
| **Franklin and the Diver** (carsonv8824) | dev.to/carsonv8824/franklin-and-the-diver-226a | Net-wielding diver protecting turtle from pollution |
| **Tidal Defence** (NSW, Australia) | ACER STEM Challenge | Clownfish, barnacles, sharks, whales defending against pollution |

### How We Differ
- **Caribbean focus** — most similar games are generic "clean the ocean" games. Ours is specifically **for Jamaica and the Caribbean**, with Kingston Harbour, real Jamaican pollution facts, and local locations.
- **Mission-based unlocking** — real-world eco-missions that earn game points.
- **Inside-the-ocean perspective** — playing as a fish, not a diver or boat.
- **Real-world logging** — missions can be logged in real life, not just scored in-game.

---

## 📎 Files in This Repository

| File | Description |
|---|---|
| `Try/deepclean_blue_v1.py` | Latest working version |
| `Try/deepclean_blue_learning.py` | Learning file |
| `Try/plan.md` | Project plan |
| `Try/Assets/` | All game sprites, images and music |
| `LICENSE` | MIT License |
| `README.md` | This file |

---

