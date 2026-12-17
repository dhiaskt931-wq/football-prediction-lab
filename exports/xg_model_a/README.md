# Model A export

Two XGBoost models as JSON, trained on all 2,651 men's matches of the StatsBomb
open data. Use them through `xg(shot)` in `src/models/xg.py`.

- `full.json`: needs the player positions (including the opposing keeper)
- `simple.json`: for shots without player positions
- `info.json`: column order, allowed categories, fixed penalty value

```python
from src.models.xg import xg

xg({"x": 108, "y": 40, "body": "Head", "assist": "cross"})
xg({"x": 108, "y": 40, "players": [{"x": 119, "y": 40, "keeper": True},
                                   {"x": 112, "y": 39.5}]})
```

Good to know
- Pitch: 120 x 80, attacking towards x = 120, goal centre at (120, 40).
- If you pass `players`, pass all of them near the shot. Anyone missing counts as
  "nobody there" and the xG gets too high.
- Honest test scores (trained on the oldest 80% only): log loss 0.2697 for full,
  0.2766 for simple, 0.2693 for StatsBomb's own xG.
- Create the files again: `python -m src.models.export`
- Data source: StatsBomb open data. Name them when you show the results.
