
from datetime import datetime
from decimal import Decimal

<<<<<<< HEAD
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    jsonify,
    abort,
    current_app,
)
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import DateField, SubmitField, IntegerField, TextAreaField
from wtforms.validators import DataRequired, NumberRange
=======
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import DateField, SubmitField, IntegerField, TextAreaField
from wtforms.validators import DataRequired
>>>>>>> origin/master

from extensions import db
from models.booking import Booking
from models.car import Car
from models.review import Review

from services.notification_service import (
    create_notification,
    notify_admins,
)

booking_bp = Blueprint('booking', __name__)

<<<<<<< HEAD
# ==================================================
# FORMS
# ==================================================
=======
>>>>>>> origin/master

class BookingForm(FlaskForm):
    pickup_date = DateField(
        'Pickup Date',
        validators=[DataRequired()],
        format='%Y-%m-%d'
    )
<<<<<<< HEAD

=======
>>>>>>> origin/master
    return_date = DateField(
        'Return Date',
        validators=[DataRequired()],
        format='%Y-%m-%d'
    )
<<<<<<< HEAD

    submit = SubmitField('Confirm Booking')

class ReviewForm(FlaskForm):
    rating = IntegerField(
        'Rating (1-5)',
        validators=[
            DataRequired(),
            NumberRange(min=1, max=5)
        ]
    )

    comment = TextAreaField('Comment')

    submit = SubmitField('Submit Review')

# ==================================================
# AVAILABILITY HELPERS
# ==================================================

def find_booking_conflict(car_id, pickup_date, return_date):
    """
    Find an existing booking that overlaps the requested dates.

    Date ranges use [pickup_date, return_date).

    This means a new booking can start on the same day
    another booking ends.
    """

    return Booking.query.filter(
        Booking.car_id == car_id,
        Booking.status.in_(['pending', 'approved']),
        Booking.pickup_date < return_date,
        Booking.return_date > pickup_date
    ).first()

# ==================================================
# CAR AVAILABILITY API
# ==================================================

@booking_bp.route('/availability/<int:car_id>', methods=['GET'])
def car_availability(car_id):

    car = db.session.get(Car, car_id)

    if not car:
        return jsonify({
            'success': False,
            'message': 'Vehicle not found.'
        }), 404

    bookings = Booking.query.filter(
        Booking.car_id == car_id,
        Booking.status.in_(['pending', 'approved'])
    ).order_by(Booking.pickup_date.asc()).all()

    unavailable_dates = [
        {
            'pickup_date': booking.pickup_date.isoformat(),
            'return_date': booking.return_date.isoformat()
        }
        for booking in bookings
    ]

    return jsonify({
        'success': True,
        'car_id': car_id,
        'unavailable_dates': unavailable_dates
    })
=======
    submit = SubmitField('Confirm Booking')


class ReviewForm(FlaskForm):
    rating = IntegerField(
        'Rating (1-5)',
        validators=[DataRequired()]
    )
    comment = TextAreaField('Comment')
    submit = SubmitField('Submit Review')

>>>>>>> origin/master

# ==================================================
# CREATE BOOKING
# ==================================================

@booking_bp.route('/book/<int:car_id>', methods=['GET', 'POST'])
@login_required
def book_car(car_id):

<<<<<<< HEAD
    car = db.session.get(Car, car_id)

    if not car:
        abort(404)

=======
    car = Car.query.get_or_404(car_id)
>>>>>>> origin/master
    form = BookingForm()

    if form.validate_on_submit():

        pickup = form.pickup_date.data
        return_date = form.return_date.data

<<<<<<< HEAD
        today = datetime.utcnow().date()

        if pickup < today:

            flash(
                'Pickup date cannot be in the past.',
                'danger'
            )

        elif return_date <= pickup:

=======
        duration = (return_date - pickup).days

        if duration <= 0:
>>>>>>> origin/master
            flash(
                'Return date must be after pickup date.',
                'danger'
            )

<<<<<<< HEAD
        elif not car.availability:

            flash(
                'This vehicle is currently unavailable.',
                'danger'
            )

        else:

            duration = (return_date - pickup).days

            try:
                # Lock the car row while checking availability.
                # This helps serialize competing booking requests
                # on databases that support SELECT FOR UPDATE.
                locked_car = (
                    db.session.query(Car)
                    .filter(Car.id == car_id)
                    .with_for_update()
                    .first()
                )

                if not locked_car or not locked_car.availability:

                    db.session.rollback()

                    flash(
                        'This vehicle is currently unavailable.',
                        'danger'
                    )

                    return redirect(
                        url_for('booking.book_car', car_id=car_id)
                    )

                conflict = find_booking_conflict(
                    car_id,
                    pickup,
                    return_date
                )

                if conflict:

                    db.session.rollback()

                    flash(
                        'This vehicle is already reserved for some '
                        'or all of your selected dates. Please choose '
                        'different dates.',
                        'danger'
                    )

                    return redirect(
                        url_for('booking.book_car', car_id=car_id)
                    )

                total_price = (
                    Decimal(duration) *
                    Decimal(str(locked_car.price_per_day))
                )

                booking = Booking(
                    user_id=current_user.id,
                    car_id=car_id,
                    pickup_date=pickup,
                    return_date=return_date,
                    total_price=total_price,
                    status='pending',
                    payment_status='pending'
                )

                db.session.add(booking)
                db.session.flush()

                booking_reference = booking.id
                car_name = locked_car.name
                customer_name = current_user.fullname
                customer_email = current_user.email

=======
        else:
            total_price = Decimal(duration) * car.price_per_day

            booking = Booking(
                user_id=current_user.id,
                car_id=car.id,
                pickup_date=pickup,
                return_date=return_date,
                total_price=total_price,
                status='pending',
            )

            try:
                db.session.add(booking)
>>>>>>> origin/master
                db.session.commit()

                # Notify customer
                create_notification(
                    user=current_user,
                    title='Booking submitted successfully',
                    message=(
<<<<<<< HEAD
                        f'Your booking for {car_name} has been submitted '
                        f'and is awaiting administrator approval. '
                        f'Booking reference: #{booking_reference}.'
=======
                        f'Your booking for {car.name} has been submitted '
                        f'and is awaiting administrator approval. '
                        f'Booking reference: #{booking.id}.'
>>>>>>> origin/master
                    ),
                    category='booking',
                    endpoint='booking.dashboard',
                    email_subject='RideNova - Booking Submitted',
                    email_body=(
<<<<<<< HEAD
                        f'Hello {customer_name},\n\n'
                        f'Your booking for {car_name} has been submitted.\n'
                        f'Booking reference: #{booking_reference}\n'
=======
                        f'Hello {current_user.fullname},\n\n'
                        f'Your booking for {car.name} has been submitted.\n'
                        f'Booking reference: #{booking.id}\n'
>>>>>>> origin/master
                        f'Pickup date: {pickup}\n'
                        f'Return date: {return_date}\n'
                        f'Total price: KES {total_price}\n\n'
                        'Your booking is awaiting administrator approval.'
                    )
                )

                # Notify administrators
                notify_admins(
                    title='New booking received',
                    message=(
<<<<<<< HEAD
                        f'{customer_name} submitted a booking '
                        f'for {car_name}. '
                        f'Booking reference: #{booking_reference}.'
=======
                        f'{current_user.fullname} submitted a booking '
                        f'for {car.name}. '
                        f'Booking reference: #{booking.id}.'
>>>>>>> origin/master
                    ),
                    category='booking',
                    email_subject='RideNova - New Booking',
                    email_body=(
                        f'A new booking has been submitted.\n\n'
<<<<<<< HEAD
                        f'Customer: {customer_name}\n'
                        f'Email: {customer_email}\n'
                        f'Vehicle: {car_name}\n'
                        f'Booking reference: #{booking_reference}\n'
=======
                        f'Customer: {current_user.fullname}\n'
                        f'Email: {current_user.email}\n'
                        f'Vehicle: {car.name}\n'
                        f'Booking reference: #{booking.id}\n'
>>>>>>> origin/master
                        f'Pickup date: {pickup}\n'
                        f'Return date: {return_date}\n'
                        f'Total price: KES {total_price}\n'
                    )
                )

                flash(
                    'Booking created successfully!',
                    'success'
                )

                return redirect(url_for('booking.dashboard'))

            except Exception:
                db.session.rollback()

<<<<<<< HEAD
                current_app.logger.exception(
                    'Booking creation failed.'
                )

=======
>>>>>>> origin/master
                flash(
                    'An error occurred while creating your booking. '
                    'Please try again.',
                    'danger'
                )

    return render_template(
        'booking.html',
        car=car,
        form=form
    )

<<<<<<< HEAD
=======

>>>>>>> origin/master
# ==================================================
# CUSTOMER DASHBOARD
# ==================================================

@booking_bp.route('/dashboard')
@login_required
def dashboard():

    bookings = (
        Booking.query
        .filter_by(user_id=current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )

    return render_template(
        'dashboard.html',
        bookings=bookings
    )

<<<<<<< HEAD
=======

>>>>>>> origin/master
# ==================================================
# CUSTOMER PROFILE
# ==================================================

@booking_bp.route('/profile')
@login_required
def profile():

    bookings = (
        Booking.query
        .filter_by(user_id=current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )

    return render_template(
        'profile.html',
        bookings=bookings
    )

<<<<<<< HEAD
=======

>>>>>>> origin/master
# ==================================================
# PAYMENT HISTORY
# ==================================================

@booking_bp.route('/payment-history')
@login_required
def payment_history():

    bookings = (
        Booking.query
        .filter_by(user_id=current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )

    return render_template(
        'payment_history.html',
        bookings=bookings
    )

<<<<<<< HEAD
=======

>>>>>>> origin/master
# ==================================================
# CANCEL BOOKING
# ==================================================

<<<<<<< HEAD
@booking_bp.route('/cancel/<int:booking_id>', methods=['POST'])
=======
@booking_bp.route('/cancel/<int:booking_id>')
>>>>>>> origin/master
@login_required
def cancel_booking(booking_id):

    booking = Booking.query.get_or_404(booking_id)

    if booking.user_id != current_user.id:

        flash(
            'You cannot cancel this booking.',
            'danger'
        )

        return redirect(url_for('booking.dashboard'))

    if booking.status == 'pending':

        booking_id_value = booking.id
        car_name = getattr(booking.car, 'name', 'a vehicle')
        customer_name = current_user.fullname

        try:
<<<<<<< HEAD
            booking.status = 'cancelled'
            db.session.commit()

=======
            db.session.delete(booking)
            db.session.commit()

            # Notify administrators about cancellation
>>>>>>> origin/master
            notify_admins(
                title='Booking cancelled',
                message=(
                    f'{customer_name} cancelled booking '
                    f'#{booking_id_value} for {car_name}.'
                ),
                category='booking',
                email_subject='RideNova - Booking Cancelled',
                email_body=(
                    f'A customer cancelled a booking.\n\n'
                    f'Customer: {customer_name}\n'
                    f'Booking reference: #{booking_id_value}\n'
                    f'Vehicle: {car_name}\n'
                )
            )

            flash(
<<<<<<< HEAD
                'Booking cancelled successfully.',
=======
                'Booking cancelled and removed.',
>>>>>>> origin/master
                'info'
            )

        except Exception:
            db.session.rollback()

            flash(
                'Could not cancel your booking. Please try again.',
                'danger'
            )

    else:

        flash(
            'Only pending bookings can be cancelled.',
            'warning'
        )

    return redirect(url_for('booking.dashboard'))

<<<<<<< HEAD
=======

>>>>>>> origin/master
# ==================================================
# ADD REVIEW
# ==================================================

@booking_bp.route('/review/<int:booking_id>', methods=['GET', 'POST'])
@login_required
def add_review(booking_id):

    booking = Booking.query.get_or_404(booking_id)

    if booking.user_id != current_user.id:

        flash(
            'You cannot review this booking.',
            'danger'
        )

        return redirect(url_for('booking.dashboard'))

    if booking.status != 'completed':

        flash(
            'You can only review completed bookings.',
            'warning'
        )

        return redirect(url_for('booking.dashboard'))

<<<<<<< HEAD
=======
    # Check if review already exists
>>>>>>> origin/master
    existing_review = Review.query.filter_by(
        booking_id=booking.id
    ).first()

    if existing_review:

        flash(
            'You have already reviewed this booking.',
            'info'
        )

        return redirect(url_for('booking.dashboard'))

    form = ReviewForm()

    if form.validate_on_submit():

        review = Review(
            user_id=current_user.id,
            car_id=booking.car_id,
            booking_id=booking.id,
            rating=form.rating.data,
<<<<<<< HEAD
            comment=form.comment.data
        )

        try:
            db.session.add(review)
            db.session.commit()

            flash(
                'Review submitted successfully!',
                'success'
            )

            return redirect(url_for('booking.dashboard'))

        except Exception:
            db.session.rollback()

            flash(
                'Could not submit your review. Please try again.',
                'danger'
            )
=======
            comment=form.comment.data,
        )

        db.session.add(review)
        db.session.commit()

        flash(
            'Review submitted successfully!',
            'success'
        )

        return redirect(url_for('booking.dashboard'))
>>>>>>> origin/master

    return render_template(
        'add_review.html',
        form=form,
        booking=booking
<<<<<<< HEAD
    )
=======
    )
>>>>>>> origin/master
