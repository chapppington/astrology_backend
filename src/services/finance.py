import aiohttp
import asyncio
from typing import Optional
from schemas.finance import CurrencyRate, FinanceRatesResponse


class FinanceService:
    def __init__(self):
        self.binance_api_url = "https://api.binance.com/api/v3"
        self.binance_currency_url = "https://www.binance.com/bapi/asset/v1/public/asset-service/product/currency"
    
    async def get_ton_usdt_rate(self) -> Optional[CurrencyRate]:
        """Получает курс TON/USDT с Binance"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.binance_api_url}/ticker/24hr?symbol=TONUSDT"
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('symbol') == 'TONUSDT':
                            return CurrencyRate(
                                id="ton-usdt",
                                symbol="TON",
                                name="The Open Network",
                                current_price=float(data['lastPrice']),
                                price_change_percentage_24h=float(data['priceChangePercent'])
                            )
            return None
        except Exception as e:
            print(f"Error fetching TON/USDT rate: {e}")
            return None

    async def get_usdt_rub_rate(self) -> Optional[float]:
        """Получает курс USDT/RUB с Binance"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.binance_currency_url) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('success') and data.get('data'):
                            for item in data['data']:
                                if item.get('pair') == 'RUB_USD':
                                    return item.get('rate')
            return None
        except Exception as e:
            print(f"Error fetching USDT/RUB rate: {e}")
            return None

    async def get_finance_rates(self) -> FinanceRatesResponse:
        """Получает все курсы валют"""
        try:
            # Получаем курсы параллельно
            ton_rate, usdt_rub_rate = await asyncio.gather(
                self.get_ton_usdt_rate(),
                self.get_usdt_rub_rate()
            )

            # Рассчитываем производные курсы
            ton_rub_rate = None
            if ton_rate and usdt_rub_rate:
                ton_rub_rate = ton_rate.current_price * usdt_rub_rate

            stars_usd = 0.013  # Фиксированный курс STARS/USDT
            stars_rub_rate = None
            if usdt_rub_rate:
                stars_rub_rate = stars_usd * usdt_rub_rate

            return FinanceRatesResponse(
                ton=ton_rate,
                stars={
                    "usd": stars_usd,
                    "rub": stars_rub_rate or 0
                },
                ton_rub=ton_rub_rate,
                usdt_rub=usdt_rub_rate
            )
        except Exception as e:
            print(f"Error getting finance rates: {e}")
            return FinanceRatesResponse(
                ton=None,
                stars={"usd": 0.013, "rub": 0},
                ton_rub=None,
                usdt_rub=None
            )


finance_service = FinanceService()
