"""Distance and angle of a shot, on StatsBomb's 120 x 80 pitch (about yards)."""

import numpy as np

GOAL_X = 120
GOAL_Y = 40  # centre of the goal
HALF_GOAL = 4  # the goal is 8 yards wide, posts at y = 36 and y = 44


def shot_distance(x, y):
    """Straight line to the centre of the goal."""
    return np.hypot(GOAL_X - np.asarray(x), GOAL_Y - np.asarray(y))


def shot_angle(x, y):
    """How wide the goal looks from the ball, in degrees (0 to 180).

    Imagine a line from the ball to each post. This is the angle between them.
    """
    # A few shots are logged slightly behind the goal line: treat them as on it
    to_goal = np.maximum(GOAL_X - np.asarray(x, dtype=float), 0)
    side = np.asarray(y, dtype=float) - GOAL_Y
    to_one_post = np.arctan2(side + HALF_GOAL, to_goal)
    to_other_post = np.arctan2(side - HALF_GOAL, to_goal)
    return np.degrees(to_one_post - to_other_post)


def add_geometry(shots):
    return shots.assign(
        distance=shot_distance(shots["x"], shots["y"]),
        angle=shot_angle(shots["x"], shots["y"]),
    )
