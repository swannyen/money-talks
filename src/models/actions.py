from typing import Literal, get_args

AcceptedActions = Literal["FEE", "BUY", "SELL", "DIVIDEND", "DEPOSIT", "WATCHLIST"]

# Actions that affect portfolio holdings / cash / dividends reporting.
PORTFOLIO_ACTIONS = frozenset({"FEE", "BUY", "SELL", "DIVIDEND", "DEPOSIT"})


def is_valid_action(action: str) -> bool:
    return action in get_args(AcceptedActions)


def is_portfolio_action(action: str) -> bool:
    return str(action).strip().upper() in PORTFOLIO_ACTIONS
