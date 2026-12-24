#!/usr/bin/env python
"""
Database initialization script for Car Rental System
Creates the MySQL database and all tables
"""

from app import app, db
from models.user import User
from models.car import Car
from models.booking import Booking
from models.review import Review

def init_database():
    """Initialize the database with all tables."""
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("✓ Database tables created successfully!")
        
        # Check if admin user exists
        admin = User.query.filter_by(email='admin@carrentals.com').first()
        if not admin:
            print("\nCreating default admin user...")
            admin_user = User(
                fullname='System Admin',
                email='admin@carrentals.com',
                phone='+254 714871641',
                password='scrypt:32768:8:1:$' + 'default_password_hash',  # This will be set by Flask-WTF
                role='admin'
            )
            from werkzeug.security import generate_password_hash
            admin_user.password = generate_password_hash('Admin@123')
            db.session.add(admin_user)
            db.session.commit()
            print("✓ Admin user created!")
            print("   Email: admin@carrentals.com")
            print("   Password: Admin@123")
        
        print("\n✓ Database initialization complete!")
        print("\nDatabase Configuration:")
        print("  - Database: car_rental_system")
        print("  - Host: localhost")
        print("  - Port: 3306")
        print("\nYou can now run the app with: python app.py")

if __name__ == '__main__':
    init_database()
