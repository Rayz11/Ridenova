<<<<<<< HEAD

=======
>>>>>>> origin/master
from datetime import datetime

from extensions import db


class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
<<<<<<< HEAD

    # Customer and vehicle
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    car_id = db.Column(
        db.Integer,
        db.ForeignKey('cars.id'),
        nullable=False,
        index=True
    )

    # Booking dates
    pickup_date = db.Column(
        db.Date,
        nullable=False,
        index=True
    )

    return_date = db.Column(
        db.Date,
        nullable=False,
        index=True
    )

    # Booking price
    total_price = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    # Booking status
    status = db.Column(
        db.Enum(
            'pending',
            'approved',
            'cancelled',
            'completed',
            name='booking_status'
        ),
        nullable=False,
        default='pending'
    )

    # Payment information
    payment_method = db.Column(
        db.String(50),
        nullable=True
    )

    payment_status = db.Column(
        db.Enum(
            'pending',
            'paid',
            'failed',
            'refunded',
            name='payment_status'
        ),
        nullable=False,
        default='pending'
    )

    payment_id = db.Column(
        db.String(255),
        nullable=True
    )

    # Verified payment receipt/reference
    payment_receipt = db.Column(
        db.String(255),
        nullable=True
    )

    # Creation timestamp
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    user = db.relationship(
        'User',
        backref='bookings'
    )

    car = db.relationship(
        'Car',
        backref='bookings'
    )

    review = db.relationship(
        'Review',
        uselist=False,
        back_populates='booking',
        cascade='all, delete-orphan'
    )
=======
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    car_id = db.Column(db.Integer, db.ForeignKey('cars.id'), nullable=False)
    pickup_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date, nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.Enum('pending', 'approved', 'cancelled', 'completed', name='booking_status'), nullable=False, default='pending')
    payment_method = db.Column(db.String(50), nullable=True)  # 'mpesa', 'paypal', 'stripe', 'airtm'
    payment_status = db.Column(db.Enum('pending', 'paid', 'failed', 'refunded', name='payment_status'), nullable=False, default='pending')
    payment_id = db.Column(db.String(255), nullable=True)  # Transaction ID from payment provider
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='bookings')
    car = db.relationship('Car', backref='bookings')
    review = db.relationship('Review', uselist=False, back_populates='booking', cascade='all, delete-orphan')
>>>>>>> origin/master

    def __repr__(self):
        return f'<Booking {self.id} {self.status}>'
