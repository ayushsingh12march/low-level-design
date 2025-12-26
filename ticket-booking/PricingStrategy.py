from abc import ABC, abstractmethod
import random
from Payment import Payment, PaymentStatus


class PricingStrategy(ABC):
    @abstractmethod
    def calculate_price(self, seats: list):
        pass


class FixedPricePricingStrategy(PricingStrategy):
    def __init__(self, price: float):
        self.price = price

    def calculate_price(self, seats: list):
        total_price = 0
        for seat in seats:
            seat.price = seat.seat_type.value * self.price
            total_price += seat.price
        return total_price