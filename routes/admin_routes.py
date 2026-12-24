
from functools import wraps
import os

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    current_app,
)
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (
    StringField,
    FloatField,
    IntegerField,
    BooleanField,
    SubmitField,
    SelectField,
)
from wtforms.validators import DataRequired, NumberRange
from werkzeug.utils import secure_filename

from extensions import db
from models.car import Car
from models.user import User
from models.booking import Booking
from models.review import Review
from services.notification_service import create_notification


admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


# --------------------------------------------------
# ADMIN ACCESS CONTROL
# --------------------------------------------------

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):

        if current_user.role != 'admin':
            flash(
                'Access denied. Admin privileges required.',
                'danger'
            )
            return redirect(url_for('booking.dashboard'))

        return f(*args, **kwargs)

    return decorated_function


# --------------------------------------------------
# CAR FORM
# --------------------------------------------------

class CarForm(FlaskForm):

    name = StringField(
        'Car Name',
        validators=[DataRequired()]
    )

    brand = StringField(
        'Brand',
        validators=[DataRequired()]
    )

    model = StringField(
        'Model',
        validators=[DataRequired()]
    )

    year = IntegerField(
        'Year',
        validators=[
            DataRequired(),
            NumberRange(min=2000, max=2026)
        ]
    )

    price_per_day = FloatField(
        'Price per Day ($)',
        validators=[
            DataRequired(),
            NumberRange(min=0)
        ]
    )

    transmission = SelectField(
        'Transmission',
        choices=[
            ('Manual', 'Manual'),
            ('Automatic', 'Automatic')
        ],
        validators=[DataRequired()]
    )

    fuel_type = SelectField(
        'Fuel Type',
        choices=[
            ('Petrol', 'Petrol'),
            ('Diesel', 'Diesel'),
            ('Electric', 'Electric')
        ],
        validators=[DataRequired()]
    )

    seats = IntegerField(
        'Seats',
        validators=[
            DataRequired(),
            NumberRange(min=1, max=10)
        ]
    )

    image = FileField(
        'Upload Car Image',
        validators=[
            FileAllowed(
                ['jpg', 'jpeg', 'png', 'gif'],
                'Images only!'
            )
        ]
    )

    image_url = StringField('Or Image URL Link')

    brand_logo = FileField(
        'Upload Brand Logo',
        validators=[
            FileAllowed(
                ['jpg', 'jpeg', 'png', 'gif', 'svg'],
                'Images only!'
            )
        ]
    )

    brand_logo_url = StringField('Or Brand Logo URL Link')

    availability = BooleanField('Available')

    submit = SubmitField('Save Car')


# --------------------------------------------------
# BOOKING NOTIFICATION HELPER
# --------------------------------------------------

def notify_customer_booking_status(
    booking,
    title,
    message,
    email_subject
):
    """Create an in-app notification and attempt an email."""

    try:

        create_notification(
            user=booking.user,
            title=title,
            message=message,
            category='booking',
            endpoint='booking.dashboard',
            email_subject=email_subject,
            email_body=(
                f"Hello {booking.user.fullname},\n\n"
                f"{message}\n\n"
                "You can log in to your RideNova account "
                "to view your booking details.\n\n"
                "Thank you for choosing RideNova."
            )
        )

    except Exception:

        current_app.logger.exception(
            "Could not notify customer about booking %s",
            booking.id
        )


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@admin_bp.route('/')
@admin_required
def admin_dashboard():

    total_cars = Car.query.count()
    total_users = User.query.count()
    total_bookings = Booking.query.count()

    pending_bookings = Booking.query.filter_by(
        status='pending'
    ).count()

    pending_payments = Booking.query.filter_by(
        payment_status='pending'
    ).count()

    awaiting_approval = Booking.query.filter_by(
        status='pending',
        payment_status='paid'
    ).count()

    revenue = (
        db.session.query(
            db.func.sum(Booking.total_price)
        )
        .filter(
            Booking.payment_status == 'paid'
        )
        .scalar() or 0
    )

    recent_bookings = (
        Booking.query
        .order_by(Booking.created_at.desc())
        .limit(5)
        .all()
    )

    recent_users = (
        User.query
        .order_by(User.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        'admin/dashboard.html',
        total_cars=total_cars,
        total_users=total_users,
        total_bookings=total_bookings,
        pending_bookings=pending_bookings,
        pending_payments=pending_payments,
        awaiting_approval=awaiting_approval,
        revenue=revenue,
        recent_bookings=recent_bookings,
        recent_users=recent_users
    )


# --------------------------------------------------
# CAR MANAGEMENT
# --------------------------------------------------

@admin_bp.route('/cars')
@admin_required
def manage_cars():

    cars = (
        Car.query
        .order_by(Car.created_at.desc())
        .all()
    )

    return render_template(
        'admin/cars.html',
        cars=cars
    )


@admin_bp.route('/cars/add', methods=['GET', 'POST'])
@admin_required
def add_car():

    form = CarForm()

    if form.validate_on_submit():

        image_url = None
        brand_logo_url = None

        if form.image.data:

            image_file = form.image.data
            filename = secure_filename(image_file.filename)

            filepath = os.path.join(
                current_app.config['UPLOAD_FOLDER'],
                filename
            )

            image_file.save(filepath)

            image_url = f'/static/uploads/{filename}'

        elif form.image_url.data:

            image_url = form.image_url.data

        if form.brand_logo.data:

            logo_file = form.brand_logo.data
            logo_filename = secure_filename(
                logo_file.filename
            )

            logo_filepath = os.path.join(
                current_app.config['UPLOAD_FOLDER'],
                logo_filename
            )

            logo_file.save(logo_filepath)

            brand_logo_url = (
                f'/static/uploads/{logo_filename}'
            )

        elif form.brand_logo_url.data:

            brand_logo_url = form.brand_logo_url.data

        car = Car(
            name=form.name.data,
            brand=form.brand.data,
            model=form.model.data,
            year=form.year.data,
            price_per_day=form.price_per_day.data,
            transmission=form.transmission.data,
            fuel_type=form.fuel_type.data,
            seats=form.seats.data,
            image_url=image_url,
            brand_logo_url=brand_logo_url,
            availability=form.availability.data
        )

        db.session.add(car)
        db.session.commit()

        flash(
            'Car added successfully!',
            'success'
        )

        return redirect(
            url_for('admin.manage_cars')
        )

    return render_template(
        'admin/car_form.html',
        form=form,
        title='Add Car'
    )


@admin_bp.route('/cars/edit/<int:car_id>', methods=['GET', 'POST'])
@admin_required
def edit_car(car_id):

    car = Car.query.get_or_404(car_id)
    form = CarForm(obj=car)

    if form.validate_on_submit():

        if form.image.data:

            image_file = form.image.data
            filename = secure_filename(image_file.filename)

            filepath = os.path.join(
                current_app.config['UPLOAD_FOLDER'],
                filename
            )

            image_file.save(filepath)

            car.image_url = f'/static/uploads/{filename}'

        elif form.image_url.data:

            car.image_url = form.image_url.data

        if form.brand_logo.data:

            logo_file = form.brand_logo.data
            logo_filename = secure_filename(
                logo_file.filename
            )

            logo_filepath = os.path.join(
                current_app.config['UPLOAD_FOLDER'],
                logo_filename
            )

            logo_file.save(logo_filepath)

            car.brand_logo_url = (
                f'/static/uploads/{logo_filename}'
            )

        elif form.brand_logo_url.data:

            car.brand_logo_url = form.brand_logo_url.data

        car.name = form.name.data
        car.brand = form.brand.data
        car.model = form.model.data
        car.year = form.year.data
        car.price_per_day = form.price_per_day.data
        car.transmission = form.transmission.data
        car.fuel_type = form.fuel_type.data
        car.seats = form.seats.data
        car.availability = form.availability.data

        db.session.commit()

        flash(
            'Car updated successfully!',
            'success'
        )

        return redirect(
            url_for('admin.manage_cars')
        )

    reviews = (
        Review.query
        .filter_by(car_id=car_id)
        .order_by(Review.created_at.desc())
        .all()
    )

    return render_template(
        'admin/car_form.html',
        form=form,
        title='Edit Car',
        car=car,
        reviews=reviews
    )


@admin_bp.route('/cars/delete/<int:car_id>')
@admin_required
def delete_car(car_id):

    car = Car.query.get_or_404(car_id)

    db.session.delete(car)
    db.session.commit()

    flash(
        'Car deleted successfully!',
        'success'
    )

    return redirect(
        url_for('admin.manage_cars')
    )


# --------------------------------------------------
# USER MANAGEMENT
# --------------------------------------------------

@admin_bp.route('/users')
@admin_required
def manage_users():

    users = (
        User.query
        .order_by(User.created_at.desc())
        .all()
    )

    return render_template(
        'admin/users.html',
        users=users
    )


# --------------------------------------------------
# BOOKING MANAGEMENT
# --------------------------------------------------

@admin_bp.route('/bookings')
@admin_required
def manage_bookings():

    bookings = (
        Booking.query
        .order_by(Booking.created_at.desc())
        .all()
    )

    return render_template(
        'admin/bookings.html',
        bookings=bookings
    )


# --------------------------------------------------
# APPROVE BOOKING
# --------------------------------------------------

@admin_bp.route(
    '/bookings/approve/<int:booking_id>',
    methods=['POST']
)
@admin_required
def approve_booking(booking_id):

    booking = Booking.query.get_or_404(booking_id)

    if booking.status != 'pending':

        flash(
            'Only pending bookings can be approved.',
            'warning'
        )

        return redirect(
            url_for('admin.manage_bookings')
        )

    if booking.payment_status != 'paid':

        flash(
            'This booking cannot be approved because '
            'payment has not been verified.',
            'danger'
        )

        return redirect(
            url_for('admin.manage_bookings')
        )

    try:

        booking.status = 'approved'

        db.session.commit()

        notify_customer_booking_status(
            booking=booking,
            title='Booking Approved',
            message=(
                f'Your booking for {booking.car.name} '
                f'has been approved.'
            ),
            email_subject='RideNova - Booking Approved'
        )

        flash(
            'Booking approved successfully!',
            'success'
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            'Could not approve booking %s',
            booking.id
        )

        flash(
            'An error occurred while approving the booking.',
            'danger'
        )

    return redirect(
        url_for('admin.manage_bookings')
    )


# --------------------------------------------------
# COMPLETE BOOKING
# --------------------------------------------------

@admin_bp.route(
    '/bookings/complete/<int:booking_id>',
    methods=['POST']
)
@admin_required
def complete_booking(booking_id):

    booking = Booking.query.get_or_404(booking_id)

    if booking.status != 'approved':

        flash(
            'Only approved bookings can be completed.',
            'warning'
        )

        return redirect(
            url_for('admin.manage_bookings')
        )

    if booking.payment_status != 'paid':

        flash(
            'This booking cannot be completed because '
            'payment has not been verified.',
            'danger'
        )

        return redirect(
            url_for('admin.manage_bookings')
        )

    try:

        booking.status = 'completed'

        db.session.commit()

        notify_customer_booking_status(
            booking=booking,
            title='Booking Completed',
            message=(
                f'Your booking for {booking.car.name} '
                f'has been marked as completed.'
            ),
            email_subject='RideNova - Booking Completed'
        )

        flash(
            'Booking marked as completed!',
            'success'
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            'Could not complete booking %s',
            booking.id
        )

        flash(
            'An error occurred while completing the booking.',
            'danger'
        )

    return redirect(
        url_for('admin.manage_bookings')
    )


# --------------------------------------------------
# CANCEL BOOKING
# --------------------------------------------------

@admin_bp.route(
    '/bookings/cancel/<int:booking_id>',
    methods=['POST']
)
@admin_required
def cancel_admin_booking(booking_id):

    booking = Booking.query.get_or_404(booking_id)

    if booking.status in ['cancelled', 'completed']:

        flash(
            'This booking cannot be cancelled.',
            'warning'
        )

        return redirect(
            url_for('admin.manage_bookings')
        )

    try:

        booking.status = 'cancelled'

        db.session.commit()

        notify_customer_booking_status(
            booking=booking,
            title='Booking Cancelled',
            message=(
                f'Your booking for {booking.car.name} '
                f'has been cancelled by the administrator.'
            ),
            email_subject='RideNova - Booking Cancelled'
        )

        flash(
            'Booking cancelled successfully!',
            'warning'
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            'Could not cancel booking %s',
            booking.id
        )

        flash(
            'An error occurred while cancelling the booking.',
            'danger'
        )

    return redirect(
        url_for('admin.manage_bookings')
    )
