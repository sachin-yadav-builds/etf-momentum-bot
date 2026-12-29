# ETF momentum bot (paper trading)

A small Python bot that tests one simple investing rule on Indian ETFs. Since 27 October 2026 it also tracks the same rule on new prices with a **virtual ₹2,000**. It has no broker login and uses no real money.

## The rule

On the last trading day of each month, hold the one ETF with the best 6-month return, but only if it is above its 200-day average. If none qualifies, stay in cash. The choices are Nifty 50, Nifty Next 50, Bank Nifty, Gold, Nasdaq 100 and Nifty IT.

## Results

All figures include charges and 0.1% slippage. I ran them on 29 December 2026.

| Period | Bot | Nifty 50, buy and hold |
|---|---|---|
| Backtest to 2019 | 12.1% a year, worst fall 32% | **14.0% a year**, worst fall 27% |
| Backtest 2020 to Dec 2026 | **18.3% a year**, worst fall 25% | 12.1% a year, worst fall 36% |
| Paper test, 27 Oct to 29 Dec 2026 | -0.1% | **+10.7%** |

**The bot is well behind in the paper test.** Two months and three trades are too few to judge it, but the result is not a reason to use real money.

## What I learned

- **Small accounts lose to charges.** A second strategy buys sharp dips in large stocks. It lost nearly the whole ₹2,000 in both periods, mostly because selling costs a fixed ₹20 each time.
- **Free price data has errors.** Some days showed prices about 10 times too high, so `data.py` removes them.
- **A good backtest is not proof.** The bot lost to the index before 2020 and is losing to it now.

## Run it

```
pip install -r requirements.txt
python backtest.py          # test the rules on past prices
python paper.py             # update the virtual account, after market close
python -m unittest          # run the checks
```

| File | What it does |
|---|---|
| `strategies.py` | The trading rules |
| `engine.py` | The account, orders and charges, shared by both modes |
| `backtest.py` | Runs the rules on past prices |
| `paper.py` | Runs the virtual account and keeps a journal |
| `data.py` | Downloads prices from Yahoo Finance and removes bad ones |
| `config.py` | Settings and charges |

## Known limits

- The ETF list was chosen recently, so past results may look better than they should.
- Charges are approximate. Taxes on profit are not included.
- The dip strategy can take the account slightly below zero, because the ₹20 fee is charged even when little cash is left.

## How it was built

I built this with Claude Code. I set the goal and the limits, and Claude wrote most of the code. This is a learning project, not investment advice.
