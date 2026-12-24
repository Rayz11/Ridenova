
from datetime import datetime
import os

from flask import Flask, render_template
from flask_login import current_user
from dotenv import load_dotenv

load_dotenv()

from extensions import db, login_manager, mail, csrf

app = Flask(__name__)
app.config.from_object('config.Config')

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# Initialize extensions
db.init_app(app)
login_manager.init_app(app)
mail.init_app(app)
csrf.init_app(app)

login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'


# Import models
from models.user import User
from models.message import Message
from models.car import Car
from models.notification import Notification


# Import blueprints
from routes.auth import auth_bp
from routes.car_routes import car_bp
from routes.booking_routes import booking_bp
from routes.admin_routes import admin_bp
from routes.payment_routes import payment_bp
from routes.notifications import notifications_bp


# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(car_bp)
app.register_blueprint(booking_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(payment_bp)
app.register_blueprint(notifications_bp)


# Global template context
@app.context_processor
def inject_current_year():
    return {
        'current_year': datetime.utcnow().year
    }


# Global unread notification counter
@app.context_processor
def inject_unread_notifications_count():

    if current_user.is_authenticated:
        try:
            count = Notification.query.filter_by(
                user_id=current_user.id,
                is_read=False
            ).count()

            return {
                'unread_notifications_count': count
            }

        except Exception:
            db.session.rollback()
            app.logger.exception(
                "Could not retrieve unread notification count."
            )

    return {
        'unread_notifications_count': 0
    }


# User loader
@login_manager.user_loader
def load_user(user_id):
    try:
        return User.query.get(int(user_id))
    except (TypeError, ValueError):
        return None


# Create default admin
def create_default_admin():
    """Create default admin user if none exists."""

    with app.app_context():

        admin_exists = User.query.filter_by(
            role='admin'
        ).first()

        if not admin_exists:
            from werkzeug.security import generate_password_hash

            admin = User(
                fullname='System Administrator',
                email='admin@carrental.co.ke',
                phone='+254700123456',
                password_hash=generate_password_hash('admin123'),
                role='admin'
            )

            db.session.add(admin)
            db.session.commit()

            print("Default admin created.")


# Create database tables
with app.app_context():
    try:
        db.create_all()
        print("Database tables created successfully.")

    except Exception as e:
        db.session.rollback()
        print(f"Database initialization failed: {e}")


# Create default admin
create_default_admin()


# Home page
@app.route('/')
def home():

    featured_cars = Car.query.filter_by(
        availability=True
    ).limit(3).all()

    return render_template(
        'index.html',
        featured_cars=featured_cars
    )


# About page
@app.route('/about')
def about():
    return render_template('about.html')


# Contact page
@app.route('/contact/', methods=['GET', 'POST'])
@app.route('/contact', methods=['GET', 'POST'])
def contact():

    from flask import request, redirect, url_for, flash

    if request.method == 'POST':

        name = (request.form.get('name') or '').strip()
        email = (request.form.get('email') or '').strip()
        subject = (request.form.get('subject') or '').strip()
        body = (request.form.get('message') or '').strip()

        if not name or not email or not body:

            flash(
                'Please provide your name, email and a message.',
                'danger'
            )

            return redirect(url_for('contact'))

        msg = Message(
            name=name,
            email=email,
            subject=subject,
            body=body
        )

        try:
            db.session.add(msg)
            db.session.commit()

            flash(
                'Your message has been sent. Thank you!',
                'success'
            )

        except Exception:
            db.session.rollback()

            flash(
                'An error occurred while sending your contact message. '
                'Please try again later.',
                'danger'
            )

        return redirect(url_for('contact'))

    return render_template('contact.html')


# Run application
if __name__ == '__main__':
    app.run(debug=True)
