"""Beginner-facing text: what each strategy does, what each number means.

Everything a new investor reads in a tooltip or the Learn tab lives here, so the
wording stays consistent across the app.
"""

from __future__ import annotations

# ---------------------------------------------------------------- strategies

STRATEGY_GUIDE: dict[str, dict[str, str]] = {
    "trend": {
        "idea": "Many investors watch the 200-day average as the line between an uptrend and a "
                "downtrend. This rule owns the stock above the line and sits in cash below it.",
        "good": "Long, steady trends. It can sidestep most of a long crash.",
        "bad": "Choppy, sideways markets, where the price keeps crossing the line and each "
               "crossing costs fees.",
    },
    "ma": {
        "idea": "Compares a short-term average with a long-term one. When the short one crosses "
                "above, the recent trend is stronger than the long-run trend. The 50 and 200-day "
                "pair is called the golden cross.",
        "good": "Big, lasting moves up or down.",
        "bad": "It reacts late. It often buys after a good part of the rise and sells after a "
               "good part of the fall.",
    },
    "macd": {
        "idea": "MACD measures the gap between a 12-day and a 26-day average. When that gap starts "
                "widening upward, momentum is building. One of the most widely used indicators.",
        "good": "Catching the start of medium-term swings.",
        "bad": "It trades often, so fees and false signals add up in quiet markets.",
    },
    "breakout": {
        "idea": "A new high means buyers are paying more than anyone has for months, which often "
                "starts a bigger move. Commodity traders used this rule for decades. The shorter exit "
                "window gets you out sooner than you got in.",
        "good": "Stocks that make strong, sustained runs.",
        "bad": "Many breakouts fail and fall back, so expect plenty of small losing trades.",
    },
    "momentum": {
        "idea": "Stocks that have gone up over the last few months tend to keep going up for a "
                "while. This rule buys after a strong run and sells when the run fades.",
        "good": "Markets with persistent winners.",
        "bad": "Sudden reversals, when last quarter's winner turns quickly.",
    },
    "rsi": {
        "idea": "RSI scores recent gains against recent losses on a 0 to 100 scale. Below 30 "
                "means the stock has fallen hard and fast, which traders call oversold. This rule "
                "bets on a rebound.",
        "good": "Stocks that swing within a range and tend to bounce back.",
        "bad": "Real crashes. An oversold stock can keep falling, and this rule buys on the way down.",
    },
    "bollinger": {
        "idea": "Bollinger Bands sit two standard deviations above and below a 20-day average. "
                "A close below the lower band is an unusually large drop. This rule buys it and "
                "sells when the price gets back to the average.",
        "good": "Calm stocks that drift around a stable level.",
        "bad": "Strong downtrends, where the price can hug the lower band for weeks.",
    },
    "triple": {
        "idea": "Three averages, short, medium and long. When they line up from fastest on top to slowest "
                "on the bottom, the short, medium and long-run trends all agree the stock is rising.",
        "good": "Clear, lasting uptrends. Waiting for all three to agree filters out some false starts.",
        "bad": "It's slow. By the time all three line up, part of the move is already gone.",
    },
    "monthly": {
        "idea": "Checks the trend only once a month, against a 10-month average. Meb Faber made it "
                "popular in a 2007 paper, and it's one of the most studied timing rules.",
        "good": "Getting out of long bear markets, like 2008, while trading only a few times a year.",
        "bad": "Fast crashes and quick rebounds. A month is a long time to wait when prices move fast.",
    },
    "high52": {
        "idea": "A stock closing at its highest price in a year has buyers paying more than anyone has "
                "for twelve months. Research has found that stocks near their 52-week high tend to keep rising.",
        "good": "Leaders in strong markets that keep making new highs.",
        "bad": "Tops. The last new high before a fall looks exactly like the others.",
    },
    "adx": {
        "idea": "J. Welles Wilder's ADX measures how strong a trend is, not its direction. The +DI and "
                "−DI lines show whether buyers or sellers are pushing harder. The rule wants both: a strong "
                "trend, and buyers in charge.",
        "good": "Avoiding sideways stretches, where trend rules lose money on false signals.",
        "bad": "It reacts late, since a trend has to be under way before the ADX rises.",
    },
    "supertrend": {
        "idea": "A line that trails the price by a few times its normal daily range, then flips sides "
                "when the price crosses it. Very popular with traders because the signal is easy to see.",
        "good": "Smooth trends that move more than the stock's usual daily noise.",
        "bad": "Choppy markets that swing back and forth across the line.",
    },
    "rsi2": {
        "idea": "Larry Connors popularised buying short, sharp dips in stocks that are still in a long "
                "uptrend. A 2-day RSI below 10 means two hard down days in a row. It sells on the first bounce.",
        "good": "Index funds and large stocks in bull markets, which often snap back within days.",
        "bad": "The start of a real downturn, before the price falls under its 200-day average.",
    },
    "stoch": {
        "idea": "George Lane's stochastic shows where today's close sits in the last two weeks' range, "
                "0 at the low and 100 at the high. Turning up from below 20 hints that sellers are running out.",
        "good": "Stocks that swing up and down within a range.",
        "bad": "Strong trends, where a stock can stay near the bottom or top of its range for weeks.",
    },
    "ladder": {
        "idea": "Keep some cash ready, add to the stock when it's down from its high, and take some "
                "profit when it has rallied off its low. Long-term investors often use dip-buying ladders "
                "like this, and it's one way to rebalance between stock and cash.",
        "good": "Stocks that swing in big waves but recover, so the buys come near lows and the sales near highs.",
        "bad": "Long rallies, when the cash sits idle and the sales come too early. In a stock that "
               "never recovers, each buy is a falling knife.",
    },
    "voltarget": {
        "idea": "Wild swings tend to come with falling markets. This rule owns less when the stock is "
                "swinging hard and more when it's calm, aiming for a steady level of risk. Large "
                "funds use it, and Moreira and Muir's 2017 study found it improved risk-adjusted returns.",
        "good": "Smoother rides, with a smaller stake going into most crashes.",
        "bad": "A very volatile stock that keeps rising: it rarely owns much of it.",
    },
    "tom": {
        "idea": "Studies going back to the 1980s found that much of the stock market's gain came in a "
                "few days around the turn of each month, when salaries and pension contributions get invested.",
        "good": "Cutting time in the market to a fifth while keeping a good share of the gains.",
        "bad": "Fees. It trades every month, and the effect has been weaker in recent years.",
    },
    "halloween": {
        "idea": "\"Sell in May and go away\": stocks have historically done better from November to "
                "April than from May to October, in many countries over many decades.",
        "good": "Missing summer and autumn slumps, like the falls of 2008 and 2011.",
        "bad": "Strong summers. Missing half of every year can cost a lot when those months rise.",
    },
}

# Help text for each setting in the sidebar
PARAM_HELP = {
    "trend_window": "How many days go into the average. 200 days is about 10 months and is the most common choice.",
    "ma_kind": "SMA weights every day equally. EMA gives recent days more weight, so it reacts faster.",
    "ma_fast": "The short average follows recent prices. 50 days is about 2.5 months.",
    "ma_slow": "The long average shows the bigger trend. 200 days is about 10 months.",
    "macd_fast": "Days in the faster average. The standard is 12.",
    "macd_slow": "Days in the slower average. The standard is 26.",
    "macd_signal": "Days used to smooth the MACD line into its signal line. The standard is 9.",
    "breakout_entry": "Buy when the price closes above its highest point of this many days. 55 is the classic Turtle setting.",
    "breakout_exit": "Sell when the price drops below its lowest low over this many days. Shorter means quicker exits.",
    "momentum_lookback": "How far back to measure the return. 63 trading days is about 3 months.",
    "momentum_entry": "Buy once the return over the lookback rises above this.",
    "momentum_exit": "Sell once the return over the lookback falls below this.",
    "rsi_period": "Days used to calculate RSI. 14 is the standard.",
    "rsi_entry": "Buy when RSI falls below this level. Lower means waiting for a deeper drop.",
    "rsi_exit": "Sell when RSI climbs above this level.",
    "bollinger_window": "Days in the middle average. 20 is the standard.",
    "bollinger_width": "How far the bands sit from the average, in standard deviations. 2 is the standard. Wider means fewer, deeper buys.",
    "triple_fast": "The short average. 20 days is about a month.",
    "triple_mid": "The medium average. 50 days is about 2.5 months.",
    "triple_slow": "The long average. 200 days is about 10 months.",
    "monthly_months": "How many month-end closes go into the average. 10 is Faber's original setting.",
    "high52_lookback": "Buy on a new high over this many trading days. 252 is one year.",
    "high52_exit": "Sell when the price closes below its average over this many days.",
    "adx_period": "Days used to smooth the ADX and DI lines. 14 is Wilder's standard.",
    "adx_threshold": "The ADX level that counts as a strong trend. 25 is the usual line; 20 catches more trends.",
    "supertrend_period": "Days used to measure the average daily range (ATR). 10 is the most common setting.",
    "supertrend_multiplier": "How many average daily ranges the line trails behind. Bigger means fewer, later signals.",
    "rsi2_entry": "Buy when the 2-day RSI falls below this. Connors used 10, or 5 for deeper dips.",
    "rsi2_trend": "Only buy dips while the price is above this average, so you're buying pullbacks in an uptrend.",
    "rsi2_exit": "Sell when the price closes above this short average, usually within a few days.",
    "stoch_period": "Days in the high-low range. 14 is the standard.",
    "stoch_entry": "Buy when the lines turn up below this level. 20 is the usual oversold line.",
    "stoch_exit": "Sell when %K rises above this level. 80 is the usual overbought line.",
    "ladder_start": "How much of your money goes into the stock on day one. The rest is cash for buying dips.",
    "ladder_dip1": "First step: how far the price has to fall from its 52-week high before an extra buy.",
    "ladder_add1": "How much more to put in at the first step, as a share of your starting money.",
    "ladder_dip2": "Second step: a deeper fall from the 52-week high. It has to be deeper than the first.",
    "ladder_add2": "How much more to put in at the second step, as a share of your starting money.",
    "ladder_rally1": "First step: how far the price has to climb from its 52-week low before a sale.",
    "ladder_cut1": "How much to sell at the first step, as a share of the shares you own.",
    "ladder_rally2": "Second step: a bigger climb from the 52-week low. It has to be bigger than the first.",
    "ladder_cut2": "How much to sell at the second step, as a share of the shares you own.",
    "voltarget_target_vol": "The yearly swing you're aiming for. A broad index fund usually swings 15% to 20% a year.",
    "voltarget_lookback": "How many days of returns to measure the stock's swings from. 63 is about 3 months.",
    "tom_before": "How many trading days before the month ends to buy. 1 means the last day of the month.",
    "tom_after": "How many trading days into the new month to keep holding. 3 is the classic window.",
}

# ---------------------------------------------------------------- numbers on screen

TIPS = {
    "final_value": "What your starting money would be worth at the end, after all fees.",
    "total_return": "How much your money grew or shrank over the whole period, after fees.",
    "max_drawdown": "The biggest fall from a high point to a later low. It shows the worst stretch "
                    "you would have had to sit through.",
    "win_rate": "The share of trades that made money after fees. A strategy can win less than half "
                "its trades and still make money, if the wins are bigger than the losses.",
    "trades": "How many times the strategy bought and later sold. Each round trip pays fees twice.",
    "cagr": "The steady yearly growth rate that would give the same end result. Also called CAGR.",
    "sharpe": "Return per unit of risk. Above 1 is good, above 2 is excellent, below 0 lost money. "
              "It lets you compare a calm strategy with a bumpy one.",
    "exposure": "The share of days the strategy owned the stock. The rest of the time it was in cash.",
    "fees": "Commission plus slippage, paid on every buy and every sell.",
    "buy_and_hold": "The simplest strategy: buy on day one and never sell. Any strategy should beat "
                    "this to be worth the effort.",
    "sip": "A systematic investment plan: split your starting money evenly over the months in the range "
           "and invest one slice on the first trading day of each month, whatever the price. Also called "
           "dollar-cost averaging. The money waiting to be invested sits in cash.",
    "compare": "Buy and hold puts all the money in on day one. A monthly SIP feeds it in evenly over the "
               "range. A trading rule is only worth the effort if it beats the simple choice.",
    "orders": "How many times the rule bought or sold. Rules that scale in and out trade part of the "
              "money each time.",
    "time_range": "The stretch of history to test on. Each test starts in cash with your starting "
                  "amount on the first day. Longer ranges include more ups and downs, so they're a "
                  "tougher and fairer test.",
    "fresh_test": "Settings that look great on one stretch of history often fail on the next. This "
                  "splits your range in two and tests each part on its own.",
    "commission": "What your broker charges per trade, as a percentage of the trade. Many brokers "
                  "charge zero today, but larger trades often pay 0.01% to 0.1%.",
    "slippage": "The gap between the price you see and the price you get. Buys fill slightly "
                "higher and sells slightly lower.",
    "fixed_fee": "A flat dollar charge on every buy and every sell, on top of the percentage.",
    "risk_free": "What cash would earn risk-free, such as a savings account. Used only for the Sharpe ratio.",
    "volatility": "How much the price usually swings in a year. 50% means a typical year could "
                  "see the price 50% higher or lower than expected. A broad index fund is usually 15% to 20%.",
    "rsi": "Relative Strength Index, 0 to 100. Below 30 is often called oversold, above 70 overbought.",
}

GLOSSARY = [
    ("Backtest", "Replaying a trading rule on past prices to see what it would have done. It shows "
                 "the past, not the future."),
    ("Buy and hold", TIPS["buy_and_hold"]),
    ("Total return", TIPS["total_return"]),
    ("Average yearly return", TIPS["cagr"]),
    ("Biggest drop", "Also called maximum drawdown. " + TIPS["max_drawdown"]),
    ("Sharpe ratio", TIPS["sharpe"]),
    ("Win rate", TIPS["win_rate"]),
    ("Moving average", "The average closing price over the last N days, updated daily. It smooths "
                       "out the noise so the trend is easier to see."),
    ("Volatility", TIPS["volatility"]),
    ("Slippage", TIPS["slippage"]),
    ("Overfitting", "Tuning settings until a strategy looks great on past data, by fitting noise "
                    "that won't repeat. The fresh-data test under Results is there to catch it."),
]
