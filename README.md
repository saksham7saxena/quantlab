# QuantLab

QuantLab lets someone new to trading test classic trading rules on real prices. Pick a stock or fund, pick a rule and a time range, and see whether the rule would have beaten investing a fixed amount every month, or simply buying and holding. Prices are daily, adjusted for splits and dividends, and go back up to eleven years. Every result is explained in plain English, with an info icon on each number.

Every number on screen comes from a calculation on the downloaded prices. There is no live trading and no brokerage connection.

## Install and run

You need Python 3.10 or newer (tested with 3.12).

**Windows (PowerShell)**

```powershell
cd quantlab
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py --server.address localhost
```

**macOS / Linux**

```bash
cd quantlab
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py --server.address localhost
```

Streamlit opens the app at http://localhost:8501. `--server.address localhost` keeps it reachable only from your computer; without it, other devices on your network can open it too. It needs an internet connection to download prices from Yahoo Finance. Prices are cached for six hours.

To run the tests:

```bash
pytest
```

## Put it online

Streamlit apps need a server that stays running, so serverless hosts such as Vercel or Netlify can't run them. [Streamlit Community Cloud](https://share.streamlit.io) is free and deploys straight from this repo:

1. Sign in at share.streamlit.io with GitHub.
2. Create app, then "Deploy a public app from GitHub".
3. Repository `saksham7saxena/quantlab`, branch `main`, main file `app.py`. Under Advanced settings, pick Python 3.12.
4. Deploy. Every push to `main` updates the app.

The app needs no secrets. Prices come from Yahoo Finance, which sometimes limits requests from shared cloud servers. If a ticker won't load, wait a minute and try again.

## What it does

**Sidebar.** Three steps:

1. **Stock or fund.** One search box. Opened, it lists 50 popular stocks and 31 popular funds (VOO, QQQ, VTI, SCHD, VXUS, INDA, GLD, DRAM and more). Typing filters that list at once and, after a short pause, searches Yahoo Finance too, so stocks, ETFs and funds on most exchanges show up as you type ("shopify" finds SHOP and SHOP.TO, "reliance" finds RELIANCE.NS). Arrow keys and Enter work. Prices for non-US listings show in their own currency.
2. **Trading rule.** Pick one of 18 rules. A short card says what it does and exactly when it buys and sells. The settings sit under Adjust the rule, with a reset to the standard settings.
3. **Your money.** The starting amount. Fees and slippage (in percent), a flat fee and the cash interest rate sit under Trading costs.

**Header and filters.** The header shows the name, ticker, type, exchange and latest close. Below it are four views and a time range: 1Y, 3Y, 5Y, 10Y or Custom (a date slider). A ticker with less than ten years of history offers Max instead of the presets it can't fill. On Results, **Compare with** picks the yardstick: a monthly SIP (the default), or buy and hold.

**The two comparisons.** Both start with the same money and pay the same costs.
- **Monthly SIP** splits the money evenly over the calendar months in the range and buys one slice at the open of each month's first trading day, starting on day one. The money waiting to go in sits in cash. This is also called dollar-cost averaging.
- **Buy and hold** puts everything in at the first open and sells at the last close.

**Results.**
- The answer first: whether the rule beat the chosen comparison, what the money grew to, and three bars comparing the end values of the rule, the monthly SIP and buy and hold.
- Four numbers: total return, biggest drop, win rate and trades (for rules that scale in and out: buys and sells, and fees).
- How the money grew, year by year, and the price chart with every buy and sell.
- Under Go deeper: more numbers, and the fresh-data test, which splits the range 70/30 and tests each part on its own.

**Trades.** Every buy and sell with dates, prices, days held, fees, profit and return. For rules that scale in and out, every order instead: date, buy or sell, shares, price, amount and fees. You can download it as CSV.

**Stock insights.** Plain questions about the stock in the chosen range, grouped as how it moves, patterns and today. The statistics behind the predictability answer are one click away.

**Learn.** How a backtest works, what each rule does and when it works well or struggles (grouped by style), a glossary, and how the test is kept fair.

## Strategies

All strategies are long-only. Most are either fully invested or fully in cash. The two that scale in and out hold part of the money in the stock. The defaults are the standard settings traders use.

| Strategy | Style | Buys when | Sells when |
|---|---|---|---|
| Price vs. moving average | Follows the trend | the close is above its 200-day average | the close falls below it |
| Moving average crossover | Follows the trend | the 50-day average is above the 200-day (SMA or EMA) | it drops back below |
| Triple moving average | Follows the trend | the 20-day average is above the 50-day, and the 50-day above the 200-day | the 20-day drops below the 50-day |
| Monthly trend check | Follows the trend | at a month end, the close is above its 10-month average (Faber) | at a month end, it's below |
| MACD crossover | Follows the trend | the MACD line (12-day EMA minus 26-day EMA) is above its 9-day signal line | it drops back below |
| Breakout | Follows the trend | the close beats the highest high of the previous 55 days | the close falls below the lowest low of the previous 20 days |
| 52-week high breakout | Follows the trend | the close beats the highest high of the previous 252 days | the close falls below its 50-day average |
| Momentum | Follows the trend | the 3-month return rises above +5% | it falls below 0% |
| ADX trend strength | Follows the trend | the 14-day ADX is above 25 and +DI is above −DI | +DI drops below −DI |
| Supertrend | Follows the trend | the close is above the Supertrend line (10-day ATR, 3×) | the close falls below it |
| RSI oversold bounce | Buys the dip | the 14-day RSI drops below 30 | it rises above 70 |
| RSI(2) pullback | Buys the dip | the 2-day RSI drops below 10 while the close is above its 200-day average (Connors) | the close rises above its 5-day average |
| Bollinger band bounce | Buys the dip | the close falls below the lower band (20-day average minus 2 standard deviations) | the close rises back above the 20-day average |
| Stochastic oscillator | Buys the dip | %K crosses above %D while %D is below 20 | %K rises above 80 |
| Buy dips, sell rallies | Scales in and out | starts 50% invested; adds 10% of the money at 15% below the 52-week high and 25% more at 25% below | sells 10% of the shares at 25% above the 52-week low and 20% more at 35% above |
| Volatility targeting | Scales in and out | each month end, holds 15% ÷ the stock's 3-month volatility, up to 100%, in 10% steps | the same check: it owns less when the stock swings more |
| Turn of the month | Follows the calendar | the last trading day of each month | after the third trading day of the next |
| Sell in May | Follows the calendar | the first trading day of November | the first trading day of May |

In the dip ladder, each step fires once when the price crosses its level. A buy re-arms the sales and a sale re-arms the buys, so the rule waits for a move the other way before repeating a step.

**Scaling in and out.** A rule's target is the share of the money it wants in the stock, from 0 to 1. When the target rises from a to b, the engine spends (b − a) / (1 − a) of the cash left; when it falls, it sells (a − b) / a of the shares held. So 0 → 1 and 1 → 0 behave exactly like the all-in, all-out rules, and the SIP's equal monthly steps buy equal slices. A trade in the trade list runs from the first buy to the sale that empties the position.

## How the backtest avoids look-ahead bias

- Signals use each day's close. Orders fill at the **next trading day's open**.
- Indicators at a date only use prices up to that date. A test changes future prices and checks that no earlier signal moves.
- Indicators are computed on the whole download, so a 200-day average is ready on the first day of a 5-year range. If a range starts before a rule has enough history, the rule waits in cash and the result says so.
- The chosen range starts in cash. The fresh-data test cuts it once, in time order, into the first 70% and the last 30% of trading days, and backtests each part separately from cash.
- Slippage and commission are charged on **both entry and exit**. A position still open on a period's last day is sold at that close, with costs.
- The monthly SIP and buy and hold pay the same costs.
- A rule that sizes its position from where it started (the dip ladder) is run from the first day of each range, and again for each part of the fresh-data test.

## Metrics

| Metric | Definition |
|---|---|
| Total return | final equity / starting capital − 1 |
| Average yearly return (CAGR) | (final / start) ^ (1 / years) − 1, using calendar years |
| Sharpe ratio | mean daily excess return / standard deviation × √252 |
| Biggest drop (max drawdown) | largest fall from a previous peak in the account value |
| Win rate | share of trades that made money after fees |
| Trades | number of completed buy-and-sell round trips |
| Buys and sells | number of orders, for rules that scale in and out |

## Project layout

```
app.py                    Streamlit entry point: sidebar, header, tabs
quantlab/
  data.py                 download, listing details, cleaning, time ranges, 70/30 split
  indicators.py           SMA, EMA, Wilder RSI, MACD, Bollinger bands, channels, ATR, ADX, stochastic, Supertrend
  strategies.py           the 18 strategies (target position per day) and the settings each one offers
  guide.py                beginner text: strategy guide, hover tips, glossary
  tickers.py              the popular stocks and funds, name matching and Yahoo Finance search
  picker.py               the search box (a Streamlit v2 component): filters as you type and shows Yahoo matches
  brand.py                the logo (a Q drawn as a coin split by a price line) as SVG and favicon
  backtest.py             event-driven engine (all-in or scaled positions), cost model, buy and hold, monthly SIP
  metrics.py              return, CAGR, Sharpe, drawdown, win rate and more
  pipeline.py             runs a strategy, the monthly SIP and buy and hold over a range, the fresh-data test, yearly returns
  stats.py                distributions, volatility, autocorrelation, streaks, variance ratios, signal study
  insights.py             plain-English explanations built from results
  charts.py               Plotly figures
  theme.py                design tokens and CSS (light theme based on Stripe's design system)
  ui.py                   small HTML components
  views/                  one module per tab
tests/                    engine, strategy, metrics and statistics tests
.streamlit/config.toml    theme and server settings
assets/favicon.png        browser tab icon
```

## Notes and limits

- All-in rules use all available cash. Every rule may hold fractional shares.
- Money figures (starting amount, profit, fees) are shown with a $ sign. Share prices show in the listing's own currency.
- Search needs an internet connection. Results are cached for a day; if Yahoo search is unavailable, what you typed is tried as a ticker.
- No short selling, leverage, borrowing costs, taxes or dividends paid in cash. Dividends are already reflected in the adjusted prices.
- A ticker needs at least 100 trading days of history, and a range at least 60.
- Yahoo Finance data is free and occasionally has gaps or revisions. If the market is open, the latest bar may be incomplete.
- Run locally with `--server.address localhost` to keep the app on your computer.
- Results describe the past. They don't predict future returns and aren't investment advice.
