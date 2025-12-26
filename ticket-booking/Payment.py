import enum


class PaymentStatus(enum.Enum):
    PENDING = 1
    COMPLETED = 2
    FAILED = 3


class Payment:
    def __init__(self, id: int, amount: float, transaction_id: str, payment_status: PaymentStatus):
        self.id = id,
        self.amount = amount
        self.transcation_id = transaction_id
        self.status = payment_status
