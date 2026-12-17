# Milestone 12: paper-betting backtest (honest report)

Paper betting only. No real money was used or is intended.

## Setup (fixed before looking at results)
- Model: Dixon-Coles on xG ratings, settings from 2018/19-2020/21.
- Test: 2021/22-2025/26, 1,530 Bundesliga matches.
- Rule: 1 unit on the outcome with the highest EV per match and market,
  if EV = chance x odds - 1 >= 5%, at the best pre-closing odds (market maximum).
- CLV against fair closing odds: Pinnacle, otherwise the market average.
- The extra features of milestone 11b were not kept, so the model is the one of milestone 11.

## Result
| Market | Bets | Profit (units) | ROI | 95% luck range | Avg CLV | Beat the close |
|---|---|---|---|---|---|---|
| Home/draw/away | 1,137 | +6.5 | +0.6% | -10.4% to +11.4% | +1.3% | 54% |
| Over/under 2.5 | 892 | -44.4 | -5.0% | -12.1% to +2.0% | -1.1% | 36% |
| Both | 2,029 | -37.9 | -1.9% | -8.7% to +4.8% | +0.3% | 46% |

Max drawdown (both markets): 130 units. Longest losing run: 16 bets.

## What it means
1. **No edge shown.** Every luck range includes 0. With ~1,000 bets at average odds
   of 4.8, the ROI could be anywhere from -10% to +11% by luck alone.
2. **Home/draw/away got worse every season**: ROI +23%, +10%, -3%, -10%, -27%.
   CLV fell from +3% to -1% as well. If there ever was an edge, it is gone.
3. **Over/under loses** and the bets mostly don't beat the closing line (36%).
4. **The positive 1X2 CLV depends on "best odds"**. Against Pinnacle's own pre-closing
   odds the CLV is -2%; against the market average -4.5%. The market maximum in
   football-data contains stale or limited prices. The check "closing line as
   model" earns +22% at these odds, so a part of any profit there is that slack,
   not skill. These odds would often not be available in real life.
5. **The model is overconfident in disagreement**: average EV of the bets is 21%
   (1X2) but the real ROI is about 0%. When the model disagrees strongly with the
   market, the market is usually right (milestone 11: it predicts better).

## Leakage checks
- A model that knows the result: ROI +199% (1X2), +94% (O/U). The counting works.
- Ratings use only earlier match days (tested), settings from earlier seasons,
  bets only use pre-closing odds. Closing odds are used only for CLV.
- Not clean: these test seasons were already looked at in milestones 11 and 11b.
  That makes this result, if anything, slightly too optimistic.

## Limits
- football-data's "opening" odds are pre-closing odds collected about a day
  before kick-off, not the first odds.
- Pinnacle closing odds stop on 14.01.2026; after that CLV uses the market average.
- BTTS has no odds and is not backtested.

## Decision
The model is not good enough to beat the market. Paper betting (milestone 14) is
still useful as a live, honest test, with CLV as the main health number.
