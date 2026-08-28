import numpy as np
import pandas as pd
from decimal import Decimal
from typing import List, Dict, Tuple

class QuantLib:
    """
    Advanced Quantitative Analytics Library inspired by Vibe-Trading.
    Provides enterprise-grade risk metrics, Monte Carlo simulations, and factor research capabilities.
    """
    
    @staticmethod
    def calculate_sharpe_ratio(returns: List[float], risk_free_rate: float = 0.041) -> float:
        """Calculates the annualized Sharpe Ratio of a returns series."""
        if len(returns) < 2:
            return 0.0
            
        returns_array = np.array(returns)
        mean_return = np.mean(returns_array)
        std_dev = np.std(returns_array)
        
        if std_dev == 0:
            return 0.0
            
        # Assuming daily returns, annualized
        annualized_return = mean_return * 252
        annualized_vol = std_dev * np.sqrt(252)
        
        return float((annualized_return - risk_free_rate) / annualized_vol)
        
    @staticmethod
    def calculate_max_drawdown(equity_curve: List[float]) -> float:
        """Calculates the Maximum Drawdown from a peak."""
        if not equity_curve:
            return 0.0
            
        peak = equity_curve[0]
        max_dd = 0.0
        
        for value in equity_curve:
            if value > peak:
                peak = value
            dd = (peak - value) / peak
            if dd > max_dd:
                max_dd = dd
                
        return float(max_dd)
        
    @staticmethod
    def monte_carlo_var(current_value: float, historical_returns: List[float], confidence: float = 0.95, simulations: int = 10000) -> float:
        """
        Calculates Value at Risk (VaR) using Monte Carlo simulation.
        Generates thousands of hypothetical market paths based on historical volatility.
        """
        if len(historical_returns) < 5:
            # Fallback heuristic if not enough history
            return current_value * 0.05
            
        mu = np.mean(historical_returns)
        sigma = np.std(historical_returns)
        
        # Simulate 1-day returns
        simulated_returns = np.random.normal(mu, sigma, simulations)
        
        # Calculate VaR at confidence interval
        var_percent = np.percentile(simulated_returns, (1 - confidence) * 100)
        
        return float(abs(current_value * var_percent))
        
    @staticmethod
    def ic_correlation_matrix(alpha_signals: Dict[str, List[float]], future_returns: List[float]) -> Dict[str, float]:
        """
        Calculates Information Coefficient (IC) for multiple alpha factors.
        Determines the predictive power of different strategy signals against actual future returns.
        """
        ic_scores = {}
        for factor_name, signals in alpha_signals.items():
            if len(signals) == len(future_returns) and len(signals) > 1:
                # Rank correlation
                signal_ranks = pd.Series(signals).rank()
                return_ranks = pd.Series(future_returns).rank()
                ic = signal_ranks.corr(return_ranks)
                ic_scores[factor_name] = float(ic) if not pd.isna(ic) else 0.0
        return ic_scores
