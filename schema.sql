-- ============================================================================
-- BloodBridge Database Schema for Supabase (PostgreSQL)
-- ============================================================================

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 0. USERS & AUTHENTICATION TABLE
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    blood_group VARCHAR(5) NOT NULL CHECK (blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')),
    city VARCHAR(100),
    emergency_contact_name VARCHAR(120),
    emergency_contact_phone VARCHAR(20),
    medical_notes TEXT,
    is_donor BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 1. DONORS TABLE
CREATE TABLE IF NOT EXISTS donors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    phone VARCHAR(20) NOT NULL,
    blood_group VARCHAR(5) NOT NULL CHECK (blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')),
    city VARCHAR(100) NOT NULL,
    district VARCHAR(100),
    pincode VARCHAR(20),
    address TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    is_available BOOLEAN DEFAULT TRUE,
    last_donated_date DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. BLOOD REQUESTS TABLE
CREATE TABLE IF NOT EXISTS blood_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_name VARCHAR(120) NOT NULL,
    blood_group VARCHAR(5) NOT NULL CHECK (blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')),
    units_needed INT NOT NULL DEFAULT 1 CHECK (units_needed > 0),
    hospital_name VARCHAR(150) NOT NULL,
    city VARCHAR(100) NOT NULL,
    hospital_address TEXT,
    urgency_level VARCHAR(20) NOT NULL DEFAULT 'urgent' CHECK (urgency_level IN ('critical', 'urgent', 'standard')),
    status VARCHAR(20) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'fulfilled', 'cancelled')),
    contact_person VARCHAR(120) NOT NULL,
    contact_phone VARCHAR(20) NOT NULL,
    additional_notes TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. DONATION PLEDGES / RESPONSES TABLE
CREATE TABLE IF NOT EXISTS pledges (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    request_id UUID REFERENCES blood_requests(id) ON DELETE CASCADE,
    donor_id UUID REFERENCES donors(id) ON DELETE SET NULL,
    donor_name VARCHAR(120) NOT NULL,
    donor_phone VARCHAR(20) NOT NULL,
    donor_blood_group VARCHAR(5) NOT NULL,
    pledge_status VARCHAR(20) DEFAULT 'pledged' CHECK (pledge_status IN ('pledged', 'confirmed', 'completed', 'cancelled')),
    note TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indices for rapid emergency searches
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_donors_blood_group ON donors(blood_group);
CREATE INDEX IF NOT EXISTS idx_donors_city ON donors(city);
CREATE INDEX IF NOT EXISTS idx_donors_available ON donors(is_available);
CREATE INDEX IF NOT EXISTS idx_requests_status ON blood_requests(status);
CREATE INDEX IF NOT EXISTS idx_requests_urgency ON blood_requests(urgency_level);
CREATE INDEX IF NOT EXISTS idx_requests_city ON blood_requests(city);

-- Sample Data for Initial Exploration
INSERT INTO donors (full_name, email, phone, blood_group, city, district, pincode, is_available, last_donated_date, latitude, longitude)
VALUES 
('Dr. Rajesh Sharma', 'rajesh.sharma@example.com', '+919876543210', 'O-', 'New Delhi', 'Central Delhi', '110001', TRUE, '2026-06-15', 28.6139, 77.2090),
('Priya Sundaram', 'priya.sundaram@example.com', '+919812345678', 'A+', 'Mumbai', 'Mumbai Suburban', '400050', TRUE, '2026-08-10', 19.0760, 72.8777),
('Amit Verma', 'amit.verma@example.com', '+919823456789', 'B+', 'Bengaluru', 'Bengaluru Urban', '560001', TRUE, '2026-05-20', 12.9716, 77.5946),
('Ananya Patel', 'ananya.p@example.com', '+919834567890', 'O+', 'New Delhi', 'South Delhi', '110017', TRUE, '2026-09-01', 28.5355, 77.2185),
('Rahul Nair', 'rahul.nair@example.com', '+919845678901', 'AB+', 'Bengaluru', 'Bengaluru Urban', '560034', TRUE, '2026-07-22', 12.9352, 77.6245),
('Sneha Roy', 'sneha.roy@example.com', '+919856789012', 'A-', 'Kolkata', 'Kolkata', '700020', TRUE, '2026-08-30', 22.5726, 88.3639),
('Karan Malhotra', 'karan.m@example.com', '+919867890123', 'O+', 'Mumbai', 'Mumbai City', '400001', FALSE, '2026-10-15', 18.9388, 72.8353)
ON CONFLICT (email) DO NOTHING;

INSERT INTO blood_requests (patient_name, blood_group, units_needed, hospital_name, city, hospital_address, urgency_level, status, contact_person, contact_phone, additional_notes, latitude, longitude)
VALUES
('Sunita Devi', 'O-', 2, 'AIIMS Emergency Ward', 'New Delhi', 'Ansari Nagar, New Delhi', 'critical', 'open', 'Dr. Mehra', '+919811122233', 'Immediate requirement for emergency cardiac surgery', 28.5672, 77.2100),
('Mohammed Irfan', 'A+', 3, 'Lilavati Hospital', 'Mumbai', 'A-791, Bandra Reclamation, Mumbai', 'urgent', 'open', 'Sarah Irfan', '+919822233344', 'Accident trauma patient, requires 3 units platelets and whole blood', 19.0514, 72.8290),
('Kavita Rao', 'B+', 1, 'Manipal Hospital', 'Bengaluru', '98 HAL Airport Rd, Kodihalli, Bengaluru', 'standard', 'open', 'Kiran Rao', '+919833344455', 'Scheduled thalassemia transfusion within 24 hours', 12.9592, 77.6476)
ON CONFLICT DO NOTHING;

