# Paper-trading bot

Fake money only. Reads public Coinbase prices and cannot place orders.

- Runs Dec 29, 2026 to Jun 29, 2027 with $1,000 of pretend cash, half BTC and half ETH.
- Buys a new 24-hour high when the price is above its 200-hour average.
- Sells at a 2% loss, a 4% gain, or after 24 hours.
- Counts an assumed 0.6% fee and 0.05% slippage on every buy and sell.

Run `python3 paper-bot/bot.py` for the report and `python3 paper-bot/test_bot.py` for the tests.
Don't change the rules mid-test, or the results stop meaning anything.
