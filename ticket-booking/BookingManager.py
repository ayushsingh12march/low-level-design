import random
from Booking import Booking
from Payment import PaymentStatus
from SeatLockManager import LockingStrategy, PessimisticLockingStrategy


class BookingManager:
    """
    Manages the booking flow with pluggable locking strategy.
    
    Usage:
        # With Pessimistic (default)
        manager = BookingManager()
        
        # With Optimistic
        from SeatLockManager import OptimisticLockingStrategy
        manager = BookingManager(locking_strategy=OptimisticLockingStrategy())
    """

    def __init__(self, locking_strategy: LockingStrategy = None):
        # Default to pessimistic locking
        self.locking_strategy = locking_strategy or PessimisticLockingStrategy()

    def select_seats(self, user, seats: list, timeout_seconds: int = None) -> bool:
        """
        Step 1: User selects seats.
        For Pessimistic: Locks seats immediately
        For Optimistic: Just validates availability
        
        Args:
            timeout_seconds: If None, uses the strategy's default timeout
        
        Returns True if seats can be selected, False otherwise.
        """
        return self.locking_strategy.lock_seats(seats, user.id, timeout_seconds)

    def cancel_selection(self, user, seats: list) -> None:
        """
        User cancels their seat selection.
        Releases any locks held.
        """
        self.locking_strategy.unlock_seats(seats, user.id)

    def book_seats(self, user, show, seats: list, payment_strategy) -> Booking:
        """
        Step 2: User proceeds to payment and booking.
        
        Flow:
        1. Validate locks are still held (for pessimistic) or seats available (for optimistic)
        2. Calculate price
        3. Process payment
        4. If payment succeeds, confirm booking
        5. If payment fails, release locks
        """
        # Validate locks/availability
        if not self.locking_strategy.validate_locks(seats, user.id):
            print(f"Booking failed: Seats no longer available for user {user.id}")
            return None

        # Calculate price
        total_price = show.pricing_strategy.calculate_price(seats)
        print(f"Total price calculated: {total_price}")

        # Process payment
        payment = payment_strategy.pay(total_price)

        # Create booking if payment successful
        if payment.status == PaymentStatus.COMPLETED:
            booking = Booking(
                id=random.randint(1000, 9999),
                user=user,
                show=show,
                seats=seats,
                total_price=total_price,
                payment=payment
            )
            # Confirm booking (marks seats as BOOKED)
            booking.confirm_booking(user.id)
            print(f"Booking confirmed for user {user.id}, booking_id: {booking.booking_id}")
            return booking
        else:
            # Payment failed - release locks
            self.locking_strategy.unlock_seats(seats, user.id)
            print(f"Payment failed for user {user.id}, locks released")
            return None
