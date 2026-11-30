# Deepclean Blue — Simple Team Plan

## Project choice

Our competition project will be **Deepclean Blue**, a browser game about Caribbean ocean pollution.

Why it fits:

- It clearly addresses pollution in Jamaican and Caribbean waters.
- It is easy to show and explain in a short video.
- It can be built with a small team and limited time.
- It combines gaming, learning, and real-world environmental actions.

## What makes it special

Deepclean Blue will stand out through three ideas:

1. **Jamaica and the Caribbean:** Kingston Harbour, reefs, and local pollution will appear in the game.
2. **Play as a fish:** Players see pollution from inside the ocean instead of from a boat.
3. **Real life unlocks the game:** Players can log an environmental mission and use points to unlock another ocean region.

We will avoid claiming that the game solves pollution. We will say that it teaches, motivates, and helps players take small real-world actions.

## Main build

Use **HTML5, Canvas, and JavaScript** because it works in a normal browser and is easy to demonstrate.

The first version should include only:

- One small fish controlled with arrow keys or WASD.
- Plastic and oil-spill hazards.
- A points score and health meter.
- A collision message and short ocean fact.
- Two regions: Kingston Harbour and a coral reef.
- A mission button.
- One mission code that gives points and unlocks the second region.
- Start, pause, and restart buttons.
- Local saving so the player keeps progress.

Do not start extra features until these work reliably.

## Simple code structure

```text
Player controls
      |
      v
Fish movement
      |
      v
Collision and points
      |
      v
Mission and region unlock
      |
      v
Game screen
```

The team can explain the code as:

- **Game logic:** fish movement, hazards, points, missions, and unlock rules.
- **Game screen:** fish, ocean, plastic, oil, buttons, score, and facts.
- **Saved progress:** local browser storage.

## Diagrams to make

Keep the diagram set small:

1. **How the game works:** input -> movement -> collision -> points -> mission -> unlock.
2. **Game flowchart:** start -> play -> collision or mission -> update score -> unlock region.
3. **Code diagram:** game logic and game screen.
4. **Comparison table:** existing similar games versus Deepclean Blue.
5. **Test table:** movement, collision, mission success, mission failure, and region unlocking.

Each file will have a clear filename, such as `Deepclean-Blue-Game-Flowchart.png`.

## PowerPoint and video

The 10-minute video should follow this order:

1. Problem: marine pollution in Jamaica and the Caribbean.
2. Project: what Deepclean Blue is.
3. Why it is different: Caribbean setting, playing as a fish, and real-life missions.
4. Code: briefly show the movement, collision, points, and unlock logic.
5. Live game: show the fish, hazards, facts, mission, and second region.
6. Testing: explain what the team tested and fixed.
7. Future work: say what would be added before the Finals.
8. Conclusion: the goal and expected impact.

## Submission checklist

- Working browser game.
- Public frontend link.
- Public code link.
- Short instructions for running the game.
- Video under 10 minutes.
- Links to similar games.
- Clear screenshots and one or two diagrams.
- Slide deck.
- Team names and project description.
- Any AI use disclosed.

## Future ideas

Keep these in a separate future-project file:

- **Jamaica Sign Language (SignJA).**
- **Intel/study project**, pending clarification.

Do not add them to Deepclean Blue.
