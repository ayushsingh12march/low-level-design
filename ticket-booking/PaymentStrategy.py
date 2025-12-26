from abc import ABC, abstractmethod
import random
from Payment import Payment, PaymentStatus


class PaymentStrategy(ABC):
    @abstractmethod
    def pay(self, amount: float):
        pass


class CreditCardPayment(PaymentStrategy):
    def __init__(self, card_number: str, card_holder: str, cvv: str, expiry_date: str):
        self.card_number = card_number
        self.card_holder = card_holder
        self.cvv = cvv
        self.expiry_date = expiry_date

    def pay(self, amount: float):
        print(f"Processing credit card payment of {amount}")

        # Here would be the logic to process credit card payment
        payment_status = random.choice([PaymentStatus.COMPLETED])
        return Payment(
            id=random.randint(1000, 9999),
            amount=amount,
            transaction_id=str(random.randint(100000, 999999)),
            payment_status=payment_status
        )