from datetime import datetime
import threading
import time

from User import User
from Movie import Movie
from Location import Location
from Seat import Seat, SeatType, SeatStatus
from Screen import Screen
from Theatre import Theatre
from Show import Show
from PaymentStrategy import CreditCardPayment
from PricingStrategy import FixedPricePricingStrategy
from BookingManager import BookingManager
from SeatLockManager import PessimisticLockingStrategy, OptimisticLockingStrategy
from Booking import Booking


class Driver:
    def __init__(self):
        self.users = []
        self.movies = []
        self.locations = []
        self.seats = []
        self.screens = []
        self.theatres = []
        self.shows = []
        self.bookings = []

    def create_sample_data(self):
        """Create base data for testing."""
        # Create Users
        user1 = User(id=1, name="Alice", email="alice@example.com", phone_number="1234567890")
        user2 = User(id=2, name="Bob", email="bob@example.com", phone_number="0987654321")
        user3 = User(id=3, name="Charlie", email="charlie@example.com", phone_number="5555555555")
        self.users = [user1, user2, user3]

        # Create Movies
        movie1 = Movie(id=1, title="Inception", duration=148.0)
        self.movies = [movie1]

        # Create Location
        location1 = Location(city="New York", address="123 Broadway St")
        self.locations = [location1]

        # Create Seats for Screen 1
        screen1_seats = [
            Seat(id=1, row="A", seat_type=SeatType.FIRST_CLASS, seat_status=SeatStatus.AVAILABLE),
            Seat(id=2, row="A", seat_type=SeatType.FIRST_CLASS, seat_status=SeatStatus.AVAILABLE),
            Seat(id=3, row="B", seat_type=SeatType.BUSINESS, seat_status=SeatStatus.AVAILABLE),
            Seat(id=4, row="B", seat_type=SeatType.BUSINESS, seat_status=SeatStatus.AVAILABLE),
        ]
        self.seats = screen1_seats

        # Create Screen
        screen1 = Screen(id=1, name="Screen 1 - IMAX", seats=screen1_seats)
        self.screens = [screen1]

        # Create Theatre
        theatre1 = Theatre(id=1, name="AMC Times Square", location=location1, screens=[screen1])
        self.theatres = [theatre1]

        # Create Pricing Strategy
        pricing_strategy = FixedPricePricingStrategy(price=100.0)

        # Create Show
        show1 = Show(
            show_id=1,
            movie=movie1,
            show_time=datetime(2025, 12, 26, 14, 30),
            screen=screen1,
            pricing_strategy=pricing_strategy
        )
        self.shows = [show1]

        return screen1_seats, show1

    def demo_pessimistic_locking(self):
        """
        Demonstrate Pessimistic Locking with two users competing for same seat.
        """
        print("\n" + "="*60)
        print("DEMO: PESSIMISTIC LOCKING")
        print("="*60)
        
        screen1_seats, show1 = self.create_sample_data()
        seat_A1 = screen1_seats[0]  # Both users want this seat
        
        alice = self.users[0]
        bob = self.users[1]
        
        # Create BookingManager with Pessimistic strategy (short timeout for demo)
        booking_manager = BookingManager(
            locking_strategy=PessimisticLockingStrategy(timeout_seconds=3)
        )
        
        payment_strategy = CreditCardPayment(
            card_number="4111111111111111",
            card_holder="Test",
            cvv="123",
            expiry_date="12/25"
        )
        
        results = {"alice": None, "bob": None}
        
        def alice_booking():
            print(f"\n[Alice] Trying to select seat {seat_A1.id}...")
            if booking_manager.select_seats(alice, [seat_A1]):
                print(f"[Alice] Got the seat! Now going to pay...")
                time.sleep(0.5)  # Simulate some delay
                booking = booking_manager.book_seats(alice, show1, [seat_A1], payment_strategy)
                results["alice"] = booking
            else:
                print(f"[Alice] Could not get the seat")
        
        def bob_booking():
            time.sleep(0.1)  # Bob is slightly slower
            print(f"\n[Bob] Trying to select seat {seat_A1.id}...")
            if booking_manager.select_seats(bob, [seat_A1]):
                print(f"[Bob] Got the seat! Now going to pay...")
                booking = booking_manager.book_seats(bob, show1, [seat_A1], payment_strategy)
                results["bob"] = booking
            else:
                print(f"[Bob] Could not get the seat - it's locked by someone else")
        
        # Run both in parallel
        t1 = threading.Thread(target=alice_booking, name="Alice-Thread")
        t2 = threading.Thread(target=bob_booking, name="Bob-Thread")
        
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        
        print("\n--- RESULTS ---")
        print(f"Alice booking: {'SUCCESS' if results['alice'] else 'FAILED'}")
        print(f"Bob booking: {'SUCCESS' if results['bob'] else 'FAILED'}")
        print(f"Seat A1 status: {seat_A1.seat_status.name}")

    def demo_pessimistic_timeout(self):
        """
        Demonstrate timeout in Pessimistic Locking.
        Alice locks seat but doesn't pay, Bob gets it after timeout.
        """
        print("\n" + "="*60)
        print("DEMO: PESSIMISTIC LOCKING - TIMEOUT SCENARIO")
        print("="*60)
        
        screen1_seats, show1 = self.create_sample_data()
        seat_A1 = screen1_seats[0]
        
        alice = self.users[0]
        bob = self.users[1]
        
        # Short timeout for demo (2 seconds)
        booking_manager = BookingManager(
            locking_strategy=PessimisticLockingStrategy(timeout_seconds=2)
        )
        
        payment_strategy = CreditCardPayment(
            card_number="4111111111111111",
            card_holder="Test",
            cvv="123",
            expiry_date="12/25"
        )
        
        results = {"alice": None, "bob": None}
        
        def alice_abandons():
            print(f"\n[Alice] Selecting seat {seat_A1.id}...")
            if booking_manager.select_seats(alice, [seat_A1]):
                print(f"[Alice] Got the seat! But going for coffee... ☕")
                # Alice doesn't complete booking, lock will timeout
        
        def bob_waits_and_books():
            time.sleep(0.5)  # Bob tries first, fails
            print(f"\n[Bob] Trying to select seat {seat_A1.id}...")
            if not booking_manager.select_seats(bob, [seat_A1]):
                print(f"[Bob] Seat locked, waiting for it to become available...")
                
            time.sleep(100)  # Wait for Alice's lock to expire
            
            print(f"\n[Bob] Trying again after timeout...")
            if booking_manager.select_seats(bob, [seat_A1]):
                print(f"[Bob] Got it! Now paying...")
                booking = booking_manager.book_seats(bob, show1, [seat_A1], payment_strategy)
                results["bob"] = booking
        
        t1 = threading.Thread(target=alice_abandons, name="Alice-Thread")
        t2 = threading.Thread(target=bob_waits_and_books, name="Bob-Thread")
        
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        
        print("\n--- RESULTS ---")
        print(f"Alice booking: {'SUCCESS' if results['alice'] else 'ABANDONED'}")
        print(f"Bob booking: {'SUCCESS' if results['bob'] else 'FAILED'}")
        print(f"Seat A1 status: {seat_A1.seat_status.name}")

    def demo_optimistic_locking(self):
        """
        Demonstrate Optimistic Locking with two users competing for same seat.
        Both can select, first to pay wins.
        """
        print("\n" + "="*60)
        print("DEMO: OPTIMISTIC LOCKING")
        print("="*60)
        
        screen1_seats, show1 = self.create_sample_data()
        seat_A1 = screen1_seats[0]
        
        alice = self.users[0]
        bob = self.users[1]
        
        # Create BookingManager with Optimistic strategy
        booking_manager = BookingManager(
            locking_strategy=OptimisticLockingStrategy()
        )
        
        payment_strategy = CreditCardPayment(
            card_number="4111111111111111",
            card_holder="Test",
            cvv="123",
            expiry_date="12/25"
        )
        
        results = {"alice": None, "bob": None}
        
        def alice_booking():
            print(f"\n[Alice] Selecting seat {seat_A1.id}...")
            if booking_manager.select_seats(alice, [seat_A1]):
                print(f"[Alice] Added to cart, browsing other things...")
                time.sleep(1)  # Alice is slow to pay
                print(f"[Alice] Now trying to pay...")
                booking = booking_manager.book_seats(alice, show1, [seat_A1], payment_strategy)
                results["alice"] = booking
                if not booking:
                    print(f"[Alice] Oh no! Someone else booked it while I was browsing!")
        
        def bob_booking():
            time.sleep(0.1)
            print(f"\n[Bob] Selecting seat {seat_A1.id}...")
            if booking_manager.select_seats(bob, [seat_A1]):
                print(f"[Bob] Added to cart, paying immediately!")
                time.sleep(0.2)  # Bob is fast
                booking = booking_manager.book_seats(bob, show1, [seat_A1], payment_strategy)
                results["bob"] = booking
        
        t1 = threading.Thread(target=alice_booking, name="Alice-Thread")
        t2 = threading.Thread(target=bob_booking, name="Bob-Thread")
        
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        
        print("\n--- RESULTS ---")
        print(f"Alice booking: {'SUCCESS' if results['alice'] else 'FAILED (seat taken)'}")
        print(f"Bob booking: {'SUCCESS' if results['bob'] else 'FAILED'}")
        print(f"Seat A1 status: {seat_A1.seat_status.name}")

    def run(self):
        """Run all demos."""
        self.demo_pessimistic_locking()
        time.sleep(1)
        
        self.demo_pessimistic_timeout()
        time.sleep(1)
        
        self.demo_optimistic_locking()
        
        print("\n" + "="*60)
        print("ALL DEMOS COMPLETED")
        print("="*60)


if __name__ == "__main__":
    driver = Driver()
    driver.run()
