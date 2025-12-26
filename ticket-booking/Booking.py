from Payment import Payment


class Booking:
    def __init__(self, id: int, user, show, seats: list, total_price: float, payment: Payment):
        self.booking_id = id
        self.user = user
        self.show = show
        self.seats = seats
        self.total_price = total_price
        self.payment = payment

    def confirm_booking(self, user_id: int = None):
        """
        Confirm the booking by marking all seats as BOOKED.
        user_id is used for pessimistic locking validation.
        """
        for seat in self.seats:
            seat.book_seat(user_id)