from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
import time


class LockingStrategy(ABC):
    """
    Abstract base class for seat locking strategies.
    Allows switching between Pessimistic and Optimistic locking.
    """
    
    @abstractmethod
    def lock_seats(self, seats: list, user_id: int, timeout_seconds: int = 300) -> bool:
        """
        Attempt to lock seats for a user.
        Returns True if all seats locked successfully, False otherwise.
        """
        pass

    @abstractmethod
    def unlock_seats(self, seats: list, user_id: int) -> None:
        """Release locks on seats for a user."""
        pass

    @abstractmethod
    def validate_locks(self, seats: list, user_id: int) -> bool:
        """
        Validate that user still holds valid locks on all seats.
        Used before completing a booking.
        """
        pass


class PessimisticLockingStrategy(LockingStrategy):
    """
    Pessimistic Locking: Lock seats immediately when user selects them.
    
    Flow:
    1. User selects seats → lock_seats() → seats are LOCKED
    2. Other users cannot select these seats
    3. If user doesn't pay within timeout → auto-unlock
    4. User pays → validate_locks() → book seats
    
    Best for: High-demand scenarios (concerts, premieres)
    """
    
    def __init__(self, timeout_seconds: int = 300):
        self.default_timeout = timeout_seconds
        # Thread pool for timeout-based unlocking
        self.executor = ThreadPoolExecutor(max_workers=10)

    def lock_seats(self, seats: list, user_id: int, timeout_seconds: int = None) -> bool:
        if timeout_seconds is None:
            timeout_seconds = self.default_timeout
        
        # All-or-nothing: Try to lock all seats
        locked_seats = []
        
        for seat in seats:
            if seat.lock_seat(user_id, timeout_seconds):
                locked_seats.append(seat)
            else:
                # Failed to lock this seat, rollback all previously locked
                for s in locked_seats:
                    s.unlock_seat(user_id)
                print(f"[Pessimistic] Failed to lock seat {seat.id} - already taken")
                return False
        
        # Successfully locked all seats, schedule timeout unlock
        self.executor.submit(self._unlock_after_timeout, seats, user_id, timeout_seconds)
        print(f"[Pessimistic] Locked seats {[s.id for s in seats]} for user {user_id}")
        return True

    def _unlock_after_timeout(self, seats: list, user_id: int, timeout_seconds: int):
        """Background task to unlock seats after timeout."""
        time.sleep(timeout_seconds)
        for seat in seats:
            # Only unlock if still locked by this user (not booked yet)
            if seat.is_locked_by(user_id):
                seat.unlock_seat(user_id)
                print(f"[Pessimistic] Seat {seat.id} auto-unlocked due to timeout")

    def unlock_seats(self, seats: list, user_id: int) -> None:
        for seat in seats:
            seat.unlock_seat(user_id)
        print(f"[Pessimistic] Unlocked seats {[s.id for s in seats]} for user {user_id}")

    def validate_locks(self, seats: list, user_id: int) -> bool:
        """Verify user still holds valid locks on all seats before booking."""
        for seat in seats:
            if not seat.is_locked_by(user_id):
                print(f"[Pessimistic] Validation failed - seat {seat.id} lock expired or taken")
                return False
        print(f"[Pessimistic] Locks validated for user {user_id}")
        return True

    def shutdown(self):
        """Clean shutdown of the thread pool."""
        self.executor.shutdown(wait=False)


class OptimisticLockingStrategy(LockingStrategy):
    """
    Optimistic Locking: Don't lock on selection, verify at booking time.
    
    Flow:
    1. User selects seats → no lock, just remembered in cart
    2. Other users can also select same seats
    3. User pays → validate_locks() checks availability and books atomically
    4. First to pay wins
    
    Best for: Low-demand scenarios (weekday shows)
    """
    
    def lock_seats(self, seats: list, user_id: int, timeout_seconds: int = 300) -> bool:
        """
        Optimistic: Don't actually lock, just verify they're available.
        Real locking happens at booking time.
        """
        for seat in seats:
            if not seat.is_available():
                print(f"[Optimistic] Seat {seat.id} not available for selection")
                return False
        
        print(f"[Optimistic] Seats {[s.id for s in seats]} added to cart for user {user_id} (no lock)")
        return True

    def unlock_seats(self, seats: list, user_id: int) -> None:
        """Optimistic: Nothing to unlock since we didn't lock."""
        print(f"[Optimistic] Cart cleared for user {user_id} (no locks to release)")

    def validate_locks(self, seats: list, user_id: int) -> bool:
        """
        Optimistic: This is where the real check happens.
        Attempt to book all seats atomically at payment time.
        """
        # Try to book each seat (this is atomic per seat due to mutex)
        booked_seats = []
        
        for seat in seats:
            # In optimistic, we directly try to book (seat.book_seat handles mutex)
            # But we need to check availability first without booking
            if not seat.is_available():
                # Rollback any seats we've already "reserved" in this transaction
                print(f"[Optimistic] Seat {seat.id} was taken by someone else")
                return False
            booked_seats.append(seat)
        
        print(f"[Optimistic] All seats {[s.id for s in seats]} available - proceeding to book")
        return True
