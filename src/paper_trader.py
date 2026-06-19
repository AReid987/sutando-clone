import json
import time
import requests

class SolanaArbitrageEngine:
    """
    Grounded Paper Trading Engine using DexScreener API.
    Identifies real-time price gaps across Solana DEXs.
    """
    
    PENGU_MINT = "2zMMhcVQEXDtdE6vsFS7S7D5oUodfJHE8vd1gnBouauv"
    TRUMP_MINT = "6p6xgHyF7AeE6TZkSmFsko444wqoP15icUSqi2jfGiPN"
    
    DEXSCREENER_URL = "https://api.dexscreener.com/latest/dex/tokens/"

    def __init__(self):
        self.logs = []

    def get_dex_prices(self, token_mint):
        """Fetches all pairs for a token and groups by DEX."""
        try:
            response = requests.get(f"{self.DEXSCREENER_URL}{token_mint}", timeout=10)
            response.raise_for_status()
            data = response.json()
            
            pairs = data.get('pairs', [])
            # Filter for Solana only
            solana_pairs = [p for p in pairs if p.get('chainId') == 'solana']
            
            if not solana_pairs:
                return None
                
            return solana_pairs
        except Exception as e:
            print(f"Error fetching DexScreener data: {e}")
            return None

    def scan_opportunity(self, token_name, token_mint):
        """Identifies spreads between the highest and lowest DEX prices."""
        print(f"\n--- Scanning {token_name} Across Solana DEXs ---")
        
        pairs = self.get_dex_prices(token_mint)
        if not pairs:
            print(f"No Solana liquidity found for {token_name}.")
            return

        # Extract unique DEXs and their prices
        dex_prices = {}
        for p in pairs:
            dex = p.get('dexId', 'unknown')
            price = float(p.get('priceUsd', 0))
            volume = float(p.get('volume', {}).get('h24', 0))
            
            # Use the highest volume pair for each DEX to avoid low-liquidity outliers
            if dex not in dex_prices or volume > dex_prices[dex]['volume']:
                dex_prices[dex] = {'price': price, 'volume': volume, 'pair_addr': p.get('pairAddress')}

        if len(dex_prices) < 2:
            print("Insufficient cross-DEX liquidity for comparison.")
            return

        # Find min/max prices
        sorted_dexes = sorted(dex_prices.items(), key=lambda x: x[1]['price'])
        min_dex, min_data = sorted_dexes[0]
        max_dex, max_data = sorted_dexes[-1]
        
        spread = (max_data['price'] - min_data['price']) / min_data['price'] * 100
        
        print(f"LOW:  {min_dex:10} | ${min_data['price']:.8f}")
        print(f"HIGH: {max_dex:10} | ${max_data['price']:.8f}")
        print(f"SPREAD: {spread:.4f}%")
        
        if spread > 0.5:
            print(f"🚀 [PAPER OPPORTUNITY] Buy on {min_dex}, Sell on {max_dex} | Spread: {spread:.2f}%")
            self.logs.append({
                "token": token_name,
                "buy_at": min_dex,
                "sell_at": max_dex,
                "spread": spread,
                "time": time.strftime("%H:%M:%S")
            })
        else:
            print("Spread below threshold.")

    def run(self):
        self.scan_opportunity("PENGU", self.PENGU_MINT)
        self.scan_opportunity("TRUMP", self.TRUMP_MINT)

if __name__ == "__main__":
    engine = SolanaArbitrageEngine()
    engine.run()
