-- Car Rental System Database Schema
-- MySQL Database Setup

CREATE DATABASE IF NOT EXISTS car_rental_system;
USE car_rental_system;

-- Users table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fullname VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    phone VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Cars table
CREATE TABLE cars (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    brand VARCHAR(50) NOT NULL,
    model VARCHAR(50) NOT NULL,
    year INT NOT NULL,
    price_per_day DECIMAL(10,2) NOT NULL,
    transmission ENUM('Manual', 'Automatic') NOT NULL,
    fuel_type ENUM('Petrol', 'Diesel', 'Electric') NOT NULL,
    seats INT NOT NULL,
    availability BOOLEAN DEFAULT TRUE,
    image_url VARCHAR(255),
    brand_logo_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Bookings table
CREATE TABLE bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    car_id INT NOT NULL,
    pickup_date DATE NOT NULL,
    return_date DATE NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    status ENUM('pending', 'approved', 'completed', 'cancelled') DEFAULT 'pending',
    payment_method VARCHAR(50),
    payment_status ENUM('pending', 'paid', 'failed', 'refunded') DEFAULT 'pending',
    payment_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (car_id) REFERENCES cars(id) ON DELETE CASCADE
);

-- Reviews table
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    car_id INT NOT NULL,
    booking_id INT NOT NULL,
    rating INT NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (car_id) REFERENCES cars(id) ON DELETE CASCADE,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
    UNIQUE KEY unique_booking_review (booking_id)
);

-- Insert sample data
-- Admin user
INSERT INTO users (fullname, email, phone, password_hash, role) VALUES
('System Administrator', 'admin@carrental.co.ke', '+254700123456', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPjYLC7Tkz5m', 'admin');

-- Sample users
INSERT INTO users (fullname, email, phone, password_hash, role) VALUES
('John Doe', 'john@example.com', '+254711123456', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPjYLC7Tkz5m', 'user'),
('Jane Smith', 'jane@example.com', '+254722123456', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPjYLC7Tkz5m', 'user'),
('Bob Johnson', 'bob@example.com', '+254733123456', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPjYLC7Tkz5m', 'user');

-- Sample cars
INSERT INTO cars (name, brand, model, year, price_per_day, transmission, fuel_type, seats, availability, image_url) VALUES
('Toyota Corolla', 'Toyota', 'Corolla', 2022, 45.00, 'Automatic', 'Petrol', 5, TRUE, 'https://images.unsplash.com/photo-1621007947382-bb3c3994e3fb?w=600&h=400&fit=crop'),
('Honda Civic', 'Honda', 'Civic', 2023, 50.00, 'Automatic', 'Petrol', 5, TRUE, 'https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=600&h=400&fit=crop'),
('Nissan Altima', 'Nissan', 'Altima', 2022, 48.00, 'Automatic', 'Petrol', 5, TRUE, 'https://images.unsplash.com/photo-1549399735-cef2e2c3f638?w=600&h=400&fit=crop'),
('Toyota Prado', 'Toyota', 'Prado', 2021, 80.00, 'Automatic', 'Diesel', 7, TRUE, 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=600&h=400&fit=crop'),
('Mazda CX-5', 'Mazda', 'CX-5', 2023, 65.00, 'Automatic', 'Petrol', 5, TRUE, 'https://images.unsplash.com/photo-1609521263047-f8f205293f24?w=600&h=400&fit=crop'),
('BMW X3', 'BMW', 'X3', 2022, 95.00, 'Automatic', 'Petrol', 5, TRUE, 'https://images.unsplash.com/photo-1555215695-3004980ad54e?w=600&h=400&fit=crop'),
('Mercedes C-Class', 'Mercedes', 'C-Class', 2023, 100.00, 'Automatic', 'Petrol', 5, TRUE, 'https://images.unsplash.com/photo-1617788138017-80ad40651399?w=600&h=400&fit=crop'),
('Tesla Model 3', 'Tesla', 'Model 3', 2023, 120.00, 'Automatic', 'Electric', 5, TRUE, 'https://images.unsplash.com/photo-1560958089-b8a1929cea89?w=600&h=400&fit=crop');

-- Sample bookings
INSERT INTO bookings (user_id, car_id, pickup_date, return_date, total_price, status) VALUES
(2, 1, '2024-01-15', '2024-01-18', 135.00, 'completed'),
(3, 4, '2024-01-20', '2024-01-25', 400.00, 'approved'),
(2, 6, '2024-01-22', '2024-01-24', 190.00, 'completed'),
(3, 7, '2024-01-25', '2024-01-28', 300.00, 'completed'),
(2, 8, '2024-01-28', '2024-01-30', 240.00, 'completed'),
(3, 2, '2024-02-01', '2024-02-03', 100.00, 'completed'),
(2, 5, '2024-02-05', '2024-02-08', 195.00, 'completed'),
(3, 3, '2024-02-10', '2024-02-12', 96.00, 'completed');

-- Sample reviews
INSERT INTO reviews (user_id, car_id, booking_id, rating, comment) VALUES
(2, 1, 1, 5, 'Excellent car! Very comfortable and fuel efficient. The staff was very helpful throughout our rental period.'),
(3, 4, 2, 4, 'Great SUV for family trips. Spacious and powerful. Only minor issue with AC but overall good experience.'),
(2, 6, 3, 5, 'BMW X3 exceeded expectations! Smooth ride, powerful engine, and great handling. Highly recommended.'),
(3, 7, 4, 5, 'Mercedes C-Class is a luxury experience. Comfortable seats, premium interior, and excellent performance.'),
(2, 8, 5, 5, 'Tesla Model 3 is amazing! Quiet, fast acceleration, and zero emissions. Perfect for eco-conscious travelers.'),
(3, 2, 6, 4, 'Honda Civic is reliable and economical. Good fuel efficiency and comfortable for long drives.'),
(2, 5, 7, 5, 'Mazda CX-5 has great styling and performance. Fun to drive and excellent value for money.'),
(3, 3, 8, 4, 'Nissan Altima is spacious and comfortable. Good for business travel with plenty of features.');
