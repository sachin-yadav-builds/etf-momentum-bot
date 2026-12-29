"""Settings for the paper-trading bot. Edit here, not in the code."""

START_CAPITAL = 2000.0          # rupees
REINVEST_UNTIL = 50000.0        # no withdrawals before this (or 1 year)
CASH_RATE = 0.06                # yearly interest assumed on idle cash (liquid fund)

# Cheap, liquid ETFs on NSE (Yahoo tickers). One unit costs less than ₹2k.
ETFS = {
    "NIFTYBEES.NS": "Nifty 50",
    "JUNIORBEES.NS": "Nifty Next 50",
    "BANKBEES.NS": "Bank Nifty",
    "GOLDBEES.NS": "Gold",
    "MON100.NS": "Nasdaq 100",
    "ITBEES.NS": "Nifty IT",
}

# Large caps that trade under ~₹1,000 a share, for the swing strategy.
STOCKS = [
    "SBIN.NS", "ITC.NS", "TATASTEEL.NS", "NTPC.NS", "POWERGRID.NS",
    "COALINDIA.NS", "ONGC.NS", "BPCL.NS", "BEL.NS", "HINDALCO.NS",
    "WIPRO.NS", "IOC.NS", "GAIL.NS",
]

BENCHMARK = "NIFTYBEES.NS"

# Delivery (CNC) charges. Approximate; check your own broker plan and fix these.
COSTS = {
    "brokerage_per_order": 0.0,     # many brokers charge ₹0 on delivery; set yours
    "dp_charge_per_sell": 20.0,     # depository charge on each sell, per scrip
    "stt_stock": 0.001,             # 0.1% on buy and sell, stocks
    "stt_etf_sell": 0.00001,        # 0.001% on sell, equity ETFs
    "exchange": 0.0000297,          # NSE transaction charge
    "stamp_buy": 0.00015,           # stamp duty on buy
    "gst": 0.18,                    # on brokerage + exchange charges
    "slippage": 0.001,              # 0.1% worse fill than the open price
}
