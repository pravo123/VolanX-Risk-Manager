"""
═══════════════════════════════════════════════════════════════════════════════
ELITE RISK MANAGER v3.0 - HIGH WIN RATE + TRADE JOURNAL
═══════════════════════════════════════════════════════════════════════════════

CRITICAL IMPROVEMENTS:
1. TRADE JOURNAL - Stores last 1000 trades with full analytics
2. AGGRESSIVE PROFIT PROTECTION - Lock in gains early
3. SMART TRAILING STOPS - Trail immediately when green
4. ENTRY QUALITY TRACKING - Measure entry effectiveness
5. TIME-BASED ANALYTICS - Find best trading times
"""

import pandas as pd
import numpy as np
from datetime import datetime, time
import pytz
import logging
import json
import os
from typing import Dict, Optional, Tuple, List
from collections import deque
import config_optimized as config

logger = logging.getLogger(__name__)


class TradeJournal:
    """
    Maintains last 1000 trades with comprehensive analytics
    """

    def __init__(self, max_entries: int = 1000):
        self.max_entries = max_entries
        self.trades = deque(maxlen=max_entries)
        self.journal_file = getattr(config, 'JOURNAL_FILE', 'trade_journal.json')
        self._load_journal()

    def _load_journal(self):
        """Load existing journal from file"""
        try:
            if os.path.exists(self.journal_file):
                with open(self.journal_file, 'r') as f:
                    data = json.load(f)
                    for trade in data[-self.max_entries:]:
                        self.trades.append(trade)
                logger.info(f"Loaded {len(self.trades)} trades from journal")
        except Exception as e:
            logger.warning(f"Could not load journal: {e}")

    def _save_journal(self):
        """Save journal to file"""
        try:
            with open(self.journal_file, 'w') as f:
                json.dump(list(self.trades), f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Could not save journal: {e}")

    def record_trade(self, trade_data: Dict):
        """Record a new trade with full details"""
        trade_record = {
            'id': len(self.trades) + 1,
            'timestamp': datetime.now().isoformat(),
            'symbol': trade_data.get('symbol'),
            'side': trade_data.get('side'),
            'action': trade_data.get('action'),
            'quantity': trade_data.get('quantity'),
            'entry_price': trade_data.get('entry_price'),
            'exit_price': trade_data.get('exit_price'),
            'stop_loss': trade_data.get('stop_loss'),
            'take_profit': trade_data.get('take_profit'),
            'pnl': trade_data.get('pnl'),
            'pnl_percent': trade_data.get('pnl_percent'),
            'hold_time_seconds': trade_data.get('hold_time_seconds'),
            'exit_reason': trade_data.get('exit_reason'),
            'confidence': trade_data.get('confidence'),
            'signal_score': trade_data.get('signal_score'),

            # Entry quality metrics
            'vwap_at_entry': trade_data.get('vwap_at_entry'),
            'rsi_at_entry': trade_data.get('rsi_at_entry'),
            'extension_at_entry': trade_data.get('extension_at_entry'),
            'pullback_at_entry': trade_data.get('pullback_at_entry'),

            # Exit quality metrics
            'max_favorable_excursion': trade_data.get('max_favorable_excursion'),
            'max_adverse_excursion': trade_data.get('max_adverse_excursion'),
            'captured_move_percent': trade_data.get('captured_move_percent'),

            # Time analysis
            'entry_hour': datetime.now().hour,
            'entry_minute': datetime.now().minute,
            'day_of_week': datetime.now().weekday(),

            # Market context
            'daily_pnl_at_entry': trade_data.get('daily_pnl_at_entry'),
            'trade_number_today': trade_data.get('trade_number_today'),
        }

        self.trades.append(trade_record)
        self._save_journal()

        return trade_record

    def get_analytics(self) -> Dict:
        """Generate comprehensive analytics from trade history"""
        if len(self.trades) < 5:
            return {'message': 'Insufficient trades for analytics'}

        trades_df = pd.DataFrame(list(self.trades))

        # Basic stats
        total_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df['pnl'] > 0])
        losing_trades = len(trades_df[trades_df['pnl'] <= 0])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0

        # P&L stats
        total_pnl = trades_df['pnl'].sum()
        avg_win = trades_df[trades_df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
        avg_loss = trades_df[trades_df['pnl'] <= 0]['pnl'].mean() if losing_trades > 0 else 0

        # Hold time analysis
        avg_hold_time = trades_df['hold_time_seconds'].mean()
        avg_hold_winners = trades_df[trades_df['pnl'] > 0]['hold_time_seconds'].mean() if winning_trades > 0 else 0
        avg_hold_losers = trades_df[trades_df['pnl'] <= 0]['hold_time_seconds'].mean() if losing_trades > 0 else 0

        # Time of day analysis
        hourly_pnl = trades_df.groupby('entry_hour')['pnl'].agg(['sum', 'count', 'mean'])
        best_hour = hourly_pnl['sum'].idxmax() if len(hourly_pnl) > 0 else None
        worst_hour = hourly_pnl['sum'].idxmin() if len(hourly_pnl) > 0 else None

        # Symbol analysis
        symbol_pnl = trades_df.groupby('symbol')['pnl'].agg(['sum', 'count', 'mean'])
        best_symbol = symbol_pnl['sum'].idxmax() if len(symbol_pnl) > 0 else None
        worst_symbol = symbol_pnl['sum'].idxmin() if len(symbol_pnl) > 0 else None

        # Entry quality analysis
        if 'confidence' in trades_df.columns:
            high_conf_trades = trades_df[trades_df['confidence'] >= 65]
            low_conf_trades = trades_df[trades_df['confidence'] < 65]
            high_conf_wr = len(high_conf_trades[high_conf_trades['pnl'] > 0]) / len(high_conf_trades) if len(high_conf_trades) > 0 else 0
            low_conf_wr = len(low_conf_trades[low_conf_trades['pnl'] > 0]) / len(low_conf_trades) if len(low_conf_trades) > 0 else 0
        else:
            high_conf_wr = 0
            low_conf_wr = 0

        # Recent performance (last 20 trades)
        recent_trades = trades_df.tail(20)
        recent_win_rate = len(recent_trades[recent_trades['pnl'] > 0]) / len(recent_trades) if len(recent_trades) > 0 else 0
        recent_pnl = recent_trades['pnl'].sum()

        # Exit reason analysis
        exit_reasons = trades_df.groupby('exit_reason')['pnl'].agg(['sum', 'count', 'mean'])

        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': abs(avg_win * winning_trades / (avg_loss * losing_trades)) if losing_trades > 0 and avg_loss != 0 else 0,
            'avg_hold_time_seconds': avg_hold_time,
            'avg_hold_winners': avg_hold_winners,
            'avg_hold_losers': avg_hold_losers,
            'best_trading_hour': best_hour,
            'worst_trading_hour': worst_hour,
            'best_symbol': best_symbol,
            'worst_symbol': worst_symbol,
            'high_confidence_win_rate': high_conf_wr,
            'low_confidence_win_rate': low_conf_wr,
            'recent_20_win_rate': recent_win_rate,
            'recent_20_pnl': recent_pnl,
            'exit_reason_stats': exit_reasons.to_dict() if len(exit_reasons) > 0 else {},
        }

    def get_recent_trades(self, n: int = 10) -> List[Dict]:
        """Get last n trades"""
        return list(self.trades)[-n:]


class EnhancedRiskManager:
    """Elite risk management with trade journal and aggressive profit protection"""

    def __init__(self, initial_capital: float = config.ACCOUNT_SIZE):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.daily_pnl = 0
        self.daily_trades = 0
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.max_drawdown = 0
        self.peak_capital = initial_capital
        self.daily_start_capital = initial_capital
        self.trade_history = []

        # Trade Journal
        self.journal = TradeJournal(max_entries=config.MAX_JOURNAL_ENTRIES if hasattr(config, 'MAX_JOURNAL_ENTRIES') else 1000)

        # Position tracking for profit protection
        self.position_high_water = {}  # Track best price seen per position
        self.position_metrics = {}     # Track entry metrics

        # Size multiplier
        self.position_size_multiplier = 1.0

        # Cooldowns
        self.last_trade_time = None
        self.last_loss_time = None

    def can_trade(self) -> Tuple[bool, str]:
        """Check if trading is allowed"""

        daily_loss = self.daily_start_capital - self.current_capital

        if daily_loss >= config.MAX_DAILY_LOSS:
            return False, f"Daily loss limit hit (${daily_loss:.2f} >= ${config.MAX_DAILY_LOSS})"

        if self.daily_start_capital > 0:
            daily_loss_pct = daily_loss / self.daily_start_capital
            if daily_loss_pct >= config.MAX_DAILY_LOSS_PERCENT:
                return False, f"Daily loss % hit ({daily_loss_pct*100:.2f}%)"

        if self.peak_capital > 0:
            drawdown = (self.peak_capital - self.current_capital) / self.peak_capital
            if drawdown >= config.STOP_TRADING_AT_DRAWDOWN:
                return False, f"Drawdown limit hit ({drawdown*100:.2f}%)"

        if self.last_loss_time:
            elapsed = (datetime.now() - self.last_loss_time).total_seconds()
            if elapsed < config.COOLDOWN_AFTER_LOSS:
                remaining = config.COOLDOWN_AFTER_LOSS - elapsed
                return False, f"Cooldown after loss ({remaining:.0f}s remaining)"

        if self.current_capital <= 0:
            return False, "Account depleted"

        return True, "OK"

    def validate_trade(self, symbol: str, side: str, quantity: int,
                       entry_price: float, stop_loss: float,
                       current_positions: int) -> Tuple[bool, str]:
        """
        Validate a specific trade before execution
        Returns: (can_trade: bool, reason: str)
        """
        try:
            # Check general trading permission
            can_trade, reason = self.can_trade()
            if not can_trade:
                return False, reason

            # Check position limit
            if current_positions >= config.MAX_POSITIONS:
                return False, f"Max positions reached ({current_positions}/{config.MAX_POSITIONS})"

            # Calculate risk for this trade
            risk_per_share = abs(entry_price - stop_loss)
            total_risk = risk_per_share * quantity

            # Check max loss per trade
            if total_risk > config.MAX_LOSS_PER_TRADE:
                return False, f"Trade risk ${total_risk:.2f} exceeds max ${config.MAX_LOSS_PER_TRADE}"

            # Check position size limits
            position_value = entry_price * quantity
            max_position_value = self.current_capital * config.MAX_POSITION_SIZE

            if position_value > max_position_value:
                return False, f"Position ${position_value:.0f} exceeds max ${max_position_value:.0f}"

            # Check minimum position size
            min_position_value = self.current_capital * config.MIN_POSITION_SIZE
            if position_value < min_position_value:
                return False, f"Position ${position_value:.0f} below min ${min_position_value:.0f}"

            # Check daily loss headroom
            daily_loss = self.daily_start_capital - self.current_capital
            remaining_risk = config.MAX_DAILY_LOSS - daily_loss

            if total_risk > remaining_risk:
                return False, f"Trade risk ${total_risk:.2f} exceeds remaining daily limit ${remaining_risk:.2f}"

            return True, "Trade validated"

        except Exception as e:
            logger.error(f"Error validating trade: {e}")
            return False, f"Validation error: {e}"

    def calculate_position_size(self, symbol: str, entry_price: float,
                               stop_loss_price: float, volatility: float = 0) -> Tuple[int, float, float]:
        """Risk-based position sizing with volatility adjustment"""
        try:
            if hasattr(config, 'RISK_PER_TRADE_DOLLARS'):
                base_risk = config.RISK_PER_TRADE_DOLLARS
            else:
                base_risk = self.current_capital * config.RISK_PER_TRADE

            adjusted_risk = base_risk * self.position_size_multiplier

            # Volatility adjustment
            if hasattr(config, 'USE_VOLATILITY_ADJUSTMENT') and config.USE_VOLATILITY_ADJUSTMENT and volatility > 0:
                target_vol = getattr(config, 'TARGET_VOLATILITY', 0.015)
                vol_ratio = target_vol / volatility if volatility > 0 else 1.0
                vol_scalar = np.clip(vol_ratio, config.MIN_VOL_SCALAR, config.MAX_VOL_SCALAR)
                adjusted_risk *= vol_scalar

            risk_per_share = abs(entry_price - stop_loss_price)

            if risk_per_share <= 0:
                logger.warning(f"{symbol}: Invalid stop distance, using default")
                risk_per_share = entry_price * config.STOP_LOSS_PERCENT

            shares = int(adjusted_risk / risk_per_share)

            max_shares_by_loss = int(config.MAX_LOSS_PER_TRADE / risk_per_share)
            shares = min(shares, max_shares_by_loss)

            max_position_value = self.current_capital * config.MAX_POSITION_SIZE
            max_shares_by_size = int(max_position_value / entry_price)
            shares = min(shares, max_shares_by_size)

            min_position_value = self.current_capital * config.MIN_POSITION_SIZE
            min_shares = int(min_position_value / entry_price)

            if shares < min_shares:
                min_risk = min_shares * risk_per_share
                if min_risk <= config.MAX_LOSS_PER_TRADE * 1.2:
                    shares = min_shares
                else:
                    shares = 0

            shares = max(shares, 1) if shares > 0 else 0

            position_value = shares * entry_price
            actual_risk = shares * risk_per_share

            logger.info(f"""
{'='*60}
{symbol} POSITION SIZING (Elite)
{'='*60}
  Entry: ${entry_price:.2f} | Stop: ${stop_loss_price:.2f}
  Risk/Share: ${risk_per_share:.2f}
  Base Risk: ${base_risk:.2f} | Multiplier: {self.position_size_multiplier:.2f}x
  Shares: {shares} | Value: ${position_value:,.2f}
  Actual Risk: ${actual_risk:.2f} ({(actual_risk/self.current_capital)*100:.3f}%)
{'='*60}
""")

            return (shares, position_value, 1.0)

        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return (0, 0.0, 1.0)

    def calculate_stop_loss(self, symbol: str, entry_price: float,
                           side: str, atr: Optional[float] = None) -> float:
        """Calculate stop loss price"""
        stop_price, _ = self.calculate_dynamic_atr_stop(symbol, entry_price, side, atr)
        return stop_price

    def calculate_dynamic_atr_stop(self, symbol: str, entry_price: float,
                                   side: str, atr: float = None) -> Tuple[float, float]:
        """ATR-based dynamic stop loss - TIGHTER for high win rate"""
        try:
            if atr and atr > 0 and config.USE_ATR_STOPS:
                atr_pct = atr / entry_price
                stop_pct = atr_pct * config.ATR_MULTIPLIER
                stop_pct = max(config.MIN_STOP_DISTANCE_PERCENT,
                             min(stop_pct, config.MAX_STOP_DISTANCE_PERCENT))
            else:
                stop_pct = config.STOP_LOSS_PERCENT

            if side.lower() in ['buy', 'long']:
                stop_price = entry_price * (1 - stop_pct)
            else:
                stop_price = entry_price * (1 + stop_pct)

            return (round(stop_price, 2), stop_pct)

        except Exception as e:
            logger.error(f"Error calculating ATR stop: {e}")
            return (entry_price * (1 - config.STOP_LOSS_PERCENT), config.STOP_LOSS_PERCENT)

    def calculate_take_profit(self, symbol: str, entry_price: float,
                             side: str, atr: Optional[float] = None) -> float:
        """Calculate take profit - TIGHTER for high win rate"""
        try:
            tp_pct = config.TAKE_PROFIT_PERCENT

            if side.lower() in ['buy', 'long']:
                take_profit = entry_price * (1 + tp_pct)
            else:
                take_profit = entry_price * (1 - tp_pct)

            return round(take_profit, 2)

        except Exception as e:
            logger.error(f"Error calculating take profit: {e}")
            return entry_price * (1 + config.TAKE_PROFIT_PERCENT)

    def update_position_high_water(self, symbol: str, current_price: float,
                                   entry_price: float, side: str) -> Dict:
        """
        Track high water mark for trailing stop
        Returns trailing stop info
        """
        try:
            if symbol not in self.position_high_water:
                self.position_high_water[symbol] = {
                    'entry_price': entry_price,
                    'best_price': current_price,
                    'worst_price': current_price,
                    'side': side
                }

            hw = self.position_high_water[symbol]

            if side.lower() in ['buy', 'long']:
                # Track highest price for longs
                if current_price > hw['best_price']:
                    hw['best_price'] = current_price
                if current_price < hw['worst_price']:
                    hw['worst_price'] = current_price

                # Calculate MFE/MAE
                mfe = (hw['best_price'] - entry_price) / entry_price
                mae = (entry_price - hw['worst_price']) / entry_price

                # Check if trailing should be active
                profit_pct = (current_price - entry_price) / entry_price
                trail_active = profit_pct >= config.TRAILING_STOP_ACTIVATION

                if trail_active:
                    trail_stop = hw['best_price'] * (1 - config.TRAILING_STOP_DISTANCE)
                else:
                    trail_stop = None

            else:
                # Track lowest price for shorts
                if current_price < hw['best_price']:
                    hw['best_price'] = current_price
                if current_price > hw['worst_price']:
                    hw['worst_price'] = current_price

                mfe = (entry_price - hw['best_price']) / entry_price
                mae = (hw['worst_price'] - entry_price) / entry_price

                profit_pct = (entry_price - current_price) / entry_price
                trail_active = profit_pct >= config.TRAILING_STOP_ACTIVATION

                if trail_active:
                    trail_stop = hw['best_price'] * (1 + config.TRAILING_STOP_DISTANCE)
                else:
                    trail_stop = None

            return {
                'mfe': mfe,
                'mae': mae,
                'trail_active': trail_active,
                'trail_stop': trail_stop,
                'best_price': hw['best_price'],
                'current_profit_pct': profit_pct
            }

        except Exception as e:
            logger.error(f"Error updating high water mark: {e}")
            return {'trail_active': False, 'trail_stop': None}

    def check_correlation_filter(self, symbol: str, current_positions: Dict) -> Tuple[bool, str]:
        """Check if adding position would exceed correlation limits"""
        try:
            if not hasattr(config, 'ENABLE_CORRELATION_FILTER') or not config.ENABLE_CORRELATION_FILTER:
                return True, "Correlation filter disabled"

            if not current_positions:
                return True, "No existing positions"

            if not hasattr(config, 'CORRELATION_MATRIX'):
                return True, "No correlation matrix"

            symbol_corr = config.CORRELATION_MATRIX.get(symbol, {})

            for existing_symbol in current_positions.keys():
                corr = symbol_corr.get(existing_symbol, 0)
                if corr > config.MAX_CORRELATION_THRESHOLD:
                    return False, f"High correlation with {existing_symbol} ({corr:.2f})"

            return True, "Correlation check passed"

        except Exception as e:
            logger.warning(f"Correlation filter error: {e}")
            return True, "Correlation check unavailable"

    def check_time_of_day_filter(self) -> Tuple[bool, str]:
        """Check if current time is in optimal trading window"""
        try:
            if not hasattr(config, 'ENABLE_TIME_FILTERS') or not config.ENABLE_TIME_FILTERS:
                return True, "Time filter disabled"

            now = datetime.now(pytz.timezone('US/Eastern'))
            current_time = now.time()

            market_open = time(9, 30)
            market_close = time(16, 0)

            if not (market_open <= current_time < market_close):
                return False, "Outside market hours"

            if hasattr(config, 'NO_NEW_TRADES_AFTER'):
                cutoff_hour, cutoff_min = map(int, config.NO_NEW_TRADES_AFTER.split(':'))
                cutoff = time(cutoff_hour, cutoff_min)
                if current_time >= cutoff:
                    return False, "Past new trade cutoff"

            if hasattr(config, 'AVOID_FIRST_15_MIN') and config.AVOID_FIRST_15_MIN:
                avoid_until = time(9, 45)
                if current_time < avoid_until:
                    return False, "First 15 min - too volatile"

            if hasattr(config, 'AVOID_LUNCH_HOUR') and config.AVOID_LUNCH_HOUR:
                lunch_start = time(11, 30)
                lunch_end = time(13, 0)
                if lunch_start <= current_time < lunch_end:
                    return False, "Lunch hour - low edge"

            return True, "Time OK"

        except Exception as e:
            logger.warning(f"Time filter error: {e}")
            return True, "Time check unavailable"

    def should_close_all_positions(self) -> Tuple[bool, str]:
        """Check if all positions should be force-closed"""
        can_continue, reason = self.can_trade()
        if not can_continue and "Cooldown" not in reason:
            return True, f"Force close: {reason}"

        try:
            now = datetime.now(pytz.timezone('US/Eastern'))

            if hasattr(config, 'FORCE_CLOSE_TIME'):
                close_h, close_m = map(int, config.FORCE_CLOSE_TIME.split(':'))
                force_close = now.replace(hour=close_h, minute=close_m, second=0)

                if now >= force_close:
                    return True, "Force close time reached"

                minutes_to_close = (force_close - now).total_seconds() / 60
                if 0 < minutes_to_close <= 5:
                    return True, f"Approaching force close ({minutes_to_close:.0f} min)"

        except Exception as e:
            logger.warning(f"Error checking force close time: {e}")

        return False, "No force close needed"

    def record_trade(self, symbol: str, side: str, quantity: int,
                    entry_price: float, exit_price: float, pnl: float,
                    exit_reason: str = "unknown", **kwargs):
        """Record completed trade with full analytics"""

        self.total_trades += 1
        self.daily_trades += 1
        self.daily_pnl += pnl
        self.current_capital += pnl

        if self.current_capital > self.peak_capital:
            self.peak_capital = self.current_capital

        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
            self.last_loss_time = datetime.now()

        self._update_size_multiplier()

        # Get high water mark data
        hw_data = self.position_high_water.get(symbol, {})

        # Calculate metrics
        pnl_percent = ((exit_price - entry_price) / entry_price * 100) if entry_price > 0 else 0
        if side.lower() not in ['buy', 'long']:
            pnl_percent = -pnl_percent

        hold_time = kwargs.get('hold_time_seconds', 0)

        # Journal entry
        trade_data = {
            'symbol': symbol,
            'side': side,
            'action': kwargs.get('action', side),
            'quantity': quantity,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'stop_loss': kwargs.get('stop_loss'),
            'take_profit': kwargs.get('take_profit'),
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'hold_time_seconds': hold_time,
            'exit_reason': exit_reason,
            'confidence': kwargs.get('confidence', 0),
            'signal_score': kwargs.get('signal_score', 0),

            # Entry quality
            'vwap_at_entry': kwargs.get('vwap_at_entry'),
            'rsi_at_entry': kwargs.get('rsi_at_entry'),
            'extension_at_entry': kwargs.get('extension_at_entry'),
            'pullback_at_entry': kwargs.get('pullback_at_entry'),

            # Exit quality
            'max_favorable_excursion': hw_data.get('mfe', 0) if hw_data else 0,
            'max_adverse_excursion': hw_data.get('mae', 0) if hw_data else 0,

            # Context
            'daily_pnl_at_entry': kwargs.get('daily_pnl_at_entry', self.daily_pnl - pnl),
            'trade_number_today': self.daily_trades,
        }

        self.journal.record_trade(trade_data)

        # Clean up position tracking
        if symbol in self.position_high_water:
            del self.position_high_water[symbol]

        # Legacy history
        trade_record = {
            'timestamp': datetime.now(),
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'pnl': pnl,
            'capital_after': self.current_capital
        }
        self.trade_history.append(trade_record)

        if self.peak_capital > 0:
            current_dd = (self.peak_capital - self.current_capital) / self.peak_capital
            self.max_drawdown = max(self.max_drawdown, current_dd)

        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0

        logger.info(f"""
{'='*60}
TRADE RECORDED (Elite Journal)
{'='*60}
  {symbol} {side} x{quantity}
  Entry: ${entry_price:.2f} -> Exit: ${exit_price:.2f}
  P&L: ${pnl:+.2f} ({pnl_percent:+.2f}%)
  Exit Reason: {exit_reason}
  Hold Time: {hold_time:.0f}s
  
  Stats: {self.total_trades} trades | {win_rate:.1f}% WR
  Capital: ${self.current_capital:,.2f} | Daily: ${self.daily_pnl:+.2f}
{'='*60}
""")

    def _update_size_multiplier(self):
        """Update position size multiplier based on daily P&L"""
        daily_loss = self.daily_start_capital - self.current_capital

        if hasattr(config, 'DAILY_LOSS_SCALE_DOWN'):
            if daily_loss >= config.DAILY_LOSS_SCALE_DOWN:
                self.position_size_multiplier = config.SCALE_DOWN_FACTOR
                logger.info(f"Scaled down to {self.position_size_multiplier:.2f}x (daily loss ${daily_loss:.2f})")

        if hasattr(config, 'SCALE_UP_AFTER_PROFIT'):
            if self.daily_pnl >= config.SCALE_UP_AFTER_PROFIT and self.position_size_multiplier < 1.0:
                self.position_size_multiplier = min(config.SCALE_UP_FACTOR, 1.0)
                logger.info(f"Scaled up to {self.position_size_multiplier:.2f}x (daily profit ${self.daily_pnl:.2f})")

    def calculate_volatility_adjusted_size(self, symbol: str, entry_price: float,
                                          stop_loss_price: float, realized_vol: float) -> int:
        """Calculate position size adjusted for realized volatility"""
        shares, _, _ = self.calculate_position_size(symbol, entry_price, stop_loss_price, realized_vol)
        return shares

    def reset_daily_stats(self):
        """Reset daily statistics"""
        self.daily_pnl = 0
        self.daily_trades = 0
        self.daily_start_capital = self.current_capital
        self.position_size_multiplier = 1.0
        self.last_loss_time = None
        self.position_high_water.clear()
        logger.info(f"Daily stats reset. Starting capital: ${self.current_capital:,.2f}")

    def get_statistics(self) -> Dict:
        """Get comprehensive statistics"""
        win_rate = (self.winning_trades / self.total_trades) if self.total_trades > 0 else 0

        avg_win = 0
        avg_loss = 0
        if self.trade_history:
            wins = [t['pnl'] for t in self.trade_history if t['pnl'] > 0]
            losses = [t['pnl'] for t in self.trade_history if t['pnl'] <= 0]
            avg_win = np.mean(wins) if wins else 0
            avg_loss = np.mean(losses) if losses else 0

        return {
            'total_trades': self.total_trades,
            'daily_trades': self.daily_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'daily_pnl': self.daily_pnl,
            'total_pnl': self.current_capital - self.initial_capital,
            'current_capital': self.current_capital,
            'max_drawdown': self.max_drawdown,
            'peak_capital': self.peak_capital,
            'position_size_multiplier': self.position_size_multiplier,
            'journal_analytics': self.journal.get_analytics()
        }

    def get_journal_analytics(self) -> Dict:
        """Get trade journal analytics"""
        return self.journal.get_analytics()

    def get_recent_trades(self, n: int = 10) -> List[Dict]:
        """Get recent trades from journal"""
        return self.journal.get_recent_trades(n)


# Alias for backward compatibility
RiskManager = EnhancedRiskManager