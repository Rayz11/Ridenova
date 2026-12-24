from flask import Blueprint, render_template, request

from extensions import db
from models.car import Car
from models.review import Review

car_bp = Blueprint('car', __name__)


@car_bp.route('/cars')
def list_cars():
    # Get search parameters
    search = request.args.get('search', '').strip()
    brand = request.args.get('brand', '').strip()
    transmission = request.args.get('transmission', '').strip()
    fuel_type = request.args.get('fuel_type', '').strip()
    min_price = request.args.get('min_price', '').strip()
    max_price = request.args.get('max_price', '').strip()
    seats = request.args.get('seats', '').strip()

    # Start with base query
    query = Car.query.filter_by(availability=True)

    # Apply filters
    if search:
        query = query.filter(
            (Car.name.ilike(f'%{search}%')) |
            (Car.brand.ilike(f'%{search}%')) |
            (Car.model.ilike(f'%{search}%'))
        )
    if brand:
        query = query.filter(Car.brand.ilike(f'%{brand}%'))
    if transmission:
        query = query.filter(Car.transmission == transmission)
    if fuel_type:
        query = query.filter(Car.fuel_type == fuel_type)
    if min_price:
        try:
            query = query.filter(Car.price_per_day >= float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            query = query.filter(Car.price_per_day <= float(max_price))
        except ValueError:
            pass
    if seats:
        try:
            query = query.filter(Car.seats >= int(seats))
        except ValueError:
            pass

    cars = query.all()

    # Calculate average ratings for all cars
    reviews_dict = {}
    for car in cars:
        avg_rating = db.session.query(db.func.avg(Review.rating)).filter(Review.car_id == car.id).scalar() or 0
        reviews_dict[car.id] = avg_rating

    # Get unique values for filter dropdowns
    all_cars = Car.query.filter_by(availability=True).all()
    brands = sorted(set(car.brand for car in all_cars))
    transmissions = sorted(set(car.transmission for car in all_cars))
    fuel_types = sorted(set(car.fuel_type for car in all_cars))

    return render_template('cars.html', 
                         cars=cars, 
                         brands=brands, 
                         transmissions=transmissions, 
                         fuel_types=fuel_types,
                         reviews=reviews_dict,
                         search_params=request.args)


@car_bp.route('/cars/<int:car_id>')
def car_detail(car_id):
    car = Car.query.get_or_404(car_id)
    reviews = Review.query.filter_by(car_id=car_id).order_by(Review.created_at.desc()).limit(10).all()
    avg_rating = db.session.query(db.func.avg(Review.rating)).filter(Review.car_id == car_id).scalar() or 0
    return render_template('car_detail.html', car=car, reviews=reviews, avg_rating=avg_rating)
