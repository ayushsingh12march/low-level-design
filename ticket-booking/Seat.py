import enum
import threading
from datetime import datetime, timedelta


class SeatType(enum.Enum):
    ECONOMY = 1
    BUSINESS = 2
    FIRST_CLASS = 3


class SeatStatus(enum.Enum):
    AVAILABLE = 1
    BOOKED = 2
    LOCKED = 3


class Seat:
    def __init__(self, id: int, row: str, seat_type: SeatType, seat_status: SeatStatus):
        self.id = id
        self.row = row
        self.seat_type = seat_type
        self.seat_status = seat_status
        self.price = 0.0  # Will be set by pricing strategy
        
        # Lock-related attributes
        self.locked_by = None          # user_id who locked this seat
        self.lock_timeout = None       # when the lock expires
        
        # Mutex for thread-safe operations on this seat
        self._mutex = threading.Lock()

    def is_available(self) -> bool:
        """Check if seat is available (must be called within mutex or for read-only check)"""
        if self.seat_status == SeatStatus.BOOKED:
            return False
        if self.seat_status == SeatStatus.LOCKED:
            # Check if lock has expired
            if self.lock_timeout and datetime.now() > self.lock_timeout:
                self._release_lock_internal()
                return True
            return False
        return True

    def _release_lock_internal(self):
        """Internal release - called when already holding mutex"""
        self.seat_status = SeatStatus.AVAILABLE
        self.locked_by = None
        self.lock_timeout = None

    def lock_seat(self, user_id: int, timeout_seconds: int = 300) -> bool:
        """
        Thread-safe seat locking.
        Returns True if lock acquired, False otherwise.
        """
        with self._mutex:
            # Check if already locked by same user
            if self.locked_by == user_id and self.seat_status == SeatStatus.LOCKED:
                if self.lock_timeout and datetime.now() < self.lock_timeout:
                    return True  # Already locked by same user, still valid
            
            # Check availability
            if not self.is_available():
                return False
            
            # Lock the seat
            self.seat_status = SeatStatus.LOCKED
            self.locked_by = user_id
            self.lock_timeout = datetime.now() + timedelta(seconds=timeout_seconds)
            return True

    def unlock_seat(self, user_id: int) -> bool:
        """
        Thread-safe seat unlocking.
        Only the user who locked can unlock (or if lock expired).
        """
        with self._mutex:
            if self.locked_by == user_id or self.locked_by is None:
                self._release_lock_internal()
                return True
            return False

    def is_locked_by(self, user_id: int) -> bool:
        """Thread-safe check if seat is locked by specific user and lock is still valid"""
        with self._mutex:
            if self.locked_by != user_id:
                return False
            if self.lock_timeout and datetime.now() > self.lock_timeout:
                self._release_lock_internal()
                return False
            return True

    def book_seat(self, user_id: int = None) -> bool:
        """
        Thread-safe booking.
        If user_id provided, verifies they hold the lock.
        """
        with self._mutex:
            if user_id is not None and self.locked_by is not None:
                if self.locked_by != user_id:
                    return False
                # Check lock hasn't expired
                if self.lock_timeout and datetime.now() > self.lock_timeout:
                    self._release_lock_internal()
                    return False
            
            if self.seat_status == SeatStatus.BOOKED:
                return False
            
            # Book the seat
            self.seat_status = SeatStatus.BOOKED
            self.locked_by = None
            self.lock_timeout = None
            return True

    def __repr__(self):
        return f"Seat({self.id}, {self.row}, {self.seat_type.name}, {self.seat_status.name})"
