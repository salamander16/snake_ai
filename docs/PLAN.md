<!-- @author: sander schepers (with Mistral Large 4) -->
<!-- @date: 2026-12-05 -->

# Snake AI Project

## Goal
Build and compare multiple AI controllers for the classic game Snake, in order to study how different machine learning methods handle changes and uncertainty in the environment.

## Game Environment (baseline)
- Playing field: 15×15 grid
- One apple on the field at a time; eating it makes the snake grow by 1 segment
- The snake dies when it hits a wall or its own body
- Speed: 1 step per cycle (constant)

## Controllers to Build
1. **Hardcoded bot** — a hand-coded policy (e.g., pathfinding toward the apple with basic safety checks). This serves as a benchmark for the learning methods. 
   > Hamiltonian cycle, A* with hamiltonian cycle when no path, greedy, depth first, breath first, ...
2. **Reinforcement learning bot** — trained on the baseline environment (e.g., Q-learning or DQN).
3. Optional: additional methods for diversity (e.g., evolutionary algorithms, imitation of the hardcoded bot).

## Research Questions
Compare the bots along two axes: *performance* (score, survival length) and *robustness* (behavior when the environment changes). Specifically:

1. **Diversity:** How differently do the methods behave on the same environment? Do they converge on one strategy, or does each find its own?
2. **Multiple apples:** How does each bot handle several apples on the field at once?
3. **Apple growth:** How do the bots respond to apples that grow the snake (and score) by different amounts?
4. **Terrain changes:** How do they cope with obstacles, walls, or other changes to the field?
5. **Board shape:** What if the field is no longer a 15×15 square, but a rectangle, circle, or another shape?

## Follow-up Question
Based on the results: **how can models be made more robust** against changes in the environment they were not explicitly trained for? (Think: randomized training environments, curriculum learning, generalization measures.)

## Deliverables
- A Snake environment with configurable: speed, number of apples, apple growth, terrain, and board shape
- At least two implemented bots (hardcoded + RL), evaluated on the baseline
- A comparison of the bots across all research questions, with metrics
- A conclusion on robustness and recommendations for training environment-agnostic models

A note on scope: questions 2–5 each require changing the game rules, so the environment needs to be built with those variations as options from the start.
