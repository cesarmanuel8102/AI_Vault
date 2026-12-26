"""Causal exit rules for isolated Yoel research, without broker operations.

Liquidation is an estimate at the supplied quote. Future block prices and depth
are unknown. The caller must establish current, non-fill-forward quote validity.
"""
from math import isfinite

def m5_exit_triggered(move, directional_return, minute=5, require_underlying_adverse=True):
    """Keep the original condition outside M5 and for the control arm.

    Scheduling remains the caller's responsibility: no new checkpoint or
    continuous stop is introduced by this predicate.
    """
    direction_required = minute != 5 or require_underlying_adverse
    return move is not None and move <= -.25 and (
        not direction_required or directional_return < 0)

def estimate_net_liquidation(*, entry_debit, quantity, bid, multiplier, depth,
                             fee_for_sell, slippage_for_sell, realized_exit_cash=0):
    """Estimate net return using current bid and depth for hypothetical blocks.

    ``fee_for_sell(q)`` and ``slippage_for_sell(q)`` use positive block quantity
    but must price a SELL of that quantity. Each hypothetical order incurs its
    own fee. Bid, depth and cost-model state are frozen at this decision time;
    this neither forecasts future liquidity nor changes the actual fill model.
    Entry debit and earlier net sale proceeds include the cash fees actually
    booked by the simulation. All cash amounts must share the account currency.
    """
    def unavailable(reason):
        return {'status': 'UNAVAILABLE', 'reason': reason,
                'estimated_net_return': None}

    try:
        values = (entry_debit, quantity, bid, multiplier, depth, realized_exit_cash)
        if any(isinstance(v, bool) or not isfinite(float(v)) for v in values):
            return unavailable('NONFINITE_OR_BOOLEAN_INPUT')
        if quantity != int(quantity) or depth != int(depth):
            return unavailable('NONINTEGER_QUANTITY_OR_DEPTH')
        if min(entry_debit, quantity, bid, multiplier, depth) <= 0:
            return unavailable('NONPOSITIVE_INPUT')
        quantity, depth = int(quantity), int(depth)
        entry_debit, bid, multiplier = map(float, (entry_debit, bid, multiplier))
        realized_exit_cash = float(realized_exit_cash)
    except (TypeError, ValueError, OverflowError):
        return unavailable('INVALID_INPUT')

    full, remainder = divmod(quantity, depth)
    groups = [(depth, full)] if full else []
    if remainder:
        groups.append((remainder, 1))
    blocks = []
    fees = slippage_cash = remaining_cash = 0.
    for block_quantity, count in groups:
        try:
            fee = float(fee_for_sell(block_quantity))
            slip = float(slippage_for_sell(block_quantity))
        except Exception as error:
            return unavailable('COST_MODEL_' + type(error).__name__)
        if not isfinite(fee) or not isfinite(slip) or fee < 0 or not 0 <= slip < bid:
            return unavailable('INVALID_COST_ESTIMATE')
        block_cash = (bid - slip) * multiplier * block_quantity - fee
        fees += count * fee
        slippage_cash += count * slip * multiplier * block_quantity
        remaining_cash += count * block_cash
        blocks.append({'quantity': block_quantity, 'count': count,
                       'fee_per_order': fee, 'slippage_per_unit': slip,
                       'net_cash_per_order': block_cash})
    total_cash = realized_exit_cash + remaining_cash
    net_profit = total_cash - entry_debit
    net_return = net_profit / entry_debit
    if not all(isfinite(v) for v in (fees, slippage_cash, remaining_cash, total_cash, net_profit, net_return)):
        return unavailable('NONFINITE_ESTIMATE')
    return {
        'status': 'AVAILABLE_ESTIMATE', 'reason': None,
        'assumption': 'CURRENT_BID_DEPTH_AND_COST_STATE_FROZEN_FOR_EACH_BLOCK',
        'entry_debit': entry_debit, 'remaining_quantity': quantity,
        'bid': bid, 'multiplier': multiplier, 'current_depth': depth,
        'realized_exit_cash': realized_exit_cash, 'blocks': blocks,
        'estimated_order_count': sum(group['count'] for group in blocks),
        'estimated_exit_fees': fees, 'estimated_slippage_cash': slippage_cash,
        'estimated_remaining_cash': remaining_cash,
        'estimated_total_exit_cash': total_cash,
        'estimated_net_profit': net_profit,
        'estimated_net_return': net_return,
    }
