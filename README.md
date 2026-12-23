# BloodBridge – Emergency Blood Donor Discovery & Availability Platform

BloodBridge is a high-availability, emergency-oriented web platform built with **Python Flask**, **Supabase (PostgreSQL)**, **HTML5**, **CSS3**, and **JavaScript**. It bridges the critical time gap between patients needing blood transfusions and nearby, compatible blood donors during medical emergencies.

---

## 🌟 Key Features

### 1. Emergency Blood Requests & Rapid Broadcast
- **Urgency Levels**: Critical (Immediate / Surgery), Urgent (within 24 hours), and Standard transfusions.
- **WhatsApp Emergency Alerts**: 1-click generation of formatted emergency alerts with patient, hospital, and contact details ready to share across community chats.
- **Live Status Tracking**: Requesters and volunteers can track status across `Open`, `In Progress`, `Fulfilled`, and `Cancelled`.
- **Hospital Geocoding**: Captures hospital GPS coordinates for calculating precise driving distances for nearby donors.

### 2. Intelligent Medical Compatibility Matching
- Built-in ABO & Rh compatibility rules engine.
- When searching for a patient (e.g. `A+`), the platform automatically finds all safe donor types (`A+`, `A-`, `O+`, `O-`).
- Highlights Universal Donor (`O-`) and Universal Recipient (`AB+`).
- Interactive Compatibility Matrix and visual explorer.

### 3. Location-Based Proximity Search (Haversine Formula)
- Search donors by blood group, city, district, or GPS coordinates.
- "Near Me" GPS button automatically sorts donors by radial driving distance in kilometers.
- Direct-action buttons: 1-tap Phone Call (`tel:`) and pre-filled WhatsApp direct messaging.

### 4. Donor Availability & Cooldown Tracking
- Donors can instantly toggle their availability (`Active` vs `Paused`) on their dashboard.
- Automatic **90-day cooldown period** calculation based on their last donation date to ensure donor health and safety.

### 5. Dual-Mode Database Architecture (Supabase + Local SQLite)
- **Supabase (PostgreSQL)**: Live cloud database support with UUIDs, indexing, and scalable queries.
- **Zero-Config Local Fallback**: If Supabase credentials are not yet supplied, BloodBridge seamlessly runs on an embedded SQLite database (`bloodbridge_local.db`) with pre-seeded demo records so you can run the platform right out of the box!

---

## 🏗️ Project Architecture

```
bloodbridge/
├── app.py                     # Main Flask web application & REST API routes
├── config.py                  # Environment and application configuration
├── db.py                      # Database manager (Supabase client + local SQLite fallback)
├── schema.sql                 # Supabase PostgreSQL schema with sample data
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variables template
├── static/
│   ├── css/
│   │   └── style.css          # Emergency-grade medical design system
│   └── js/
│       └── main.js            # Client-side geolocation, WhatsApp share, filters
└── templates/
    ├── base.html              # Base layout with emergency ticker & navigation
    ├── index.html             # Homepage: Hero, quick search, live cases, stats
    ├── search.html            # Donor Discovery: Filter by compatibility & proximity
    ├── request_blood.html     # Emergency Blood Request creation form
    ├── requests_feed.html     # Live Blood Requests feed & filter tracker
    ├── request_detail.html    # Request details, nearby donor matches & pledges
    ├── donor_register.html    # Donor onboarding with GPS & cooldown tracking
    ├── donor_dashboard.html   # Donor self-service portal & availability switch
    ├── compatibility.html     # Interactive blood compatibility matrix
    └── setup.html             # Supabase setup guide & credentials tester
```

---

## 🚀 Quickstart Guide

### 1. Prerequisites
- Python 3.9+
- Pip package manager

### 2. Installation
Navigate to the project directory:
```bash
cd C:\Users\RANJEETA\.gemini\antigravity\scratch\bloodbridge
```

Install dependencies:
```bash
pip install -r requirements.txt
```

### 3. Running with Local SQLite (Immediate Demo)
By default, the platform runs instantly without any external setup:
```bash
python app.py
```
Open your browser and navigate to: **`http://127.0.0.1:5000`**

---

## ⚡ Connecting Live Supabase Database

1. Sign up or log into [Supabase](https://supabase.com) and create a project.
2. In Supabase, open the **SQL Editor** and paste the contents of `schema.sql`, then click **Run**.
3. Go to **Project Settings &rarr; API** in your Supabase dashboard and copy:
   - **Project URL**
   - **anon key** or **service_role key**
4. Open `.env` in the project directory and paste your keys:
   ```env
   SUPABASE_URL=https://your-project-id.supabase.co
   SUPABASE_KEY=your-supabase-key-here
   ```
5. Restart `app.py`. BloodBridge will automatically connect to Supabase!

---

## 📡 REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/stats` | Platform metrics (active donors, open requests, etc.) |
| `GET` | `/api/donors` | Filter donors (`blood_group`, `city`, `compatible_with`, `lat`, `lon`) |
| `GET` | `/api/requests` | List emergency requests (`status`, `urgency`, `city`, `blood_group`) |
| `POST` | `/api/requests` | Broadcast a new emergency blood request (JSON) |
| `GET` | `/api/compatibility/<blood_group>` | Get compatible donors & recipients for a blood group |

---

## 🛡️ License & Medical Disclaimer
BloodBridge is designed to facilitate voluntary emergency connections. It does not replace certified hospital screening, cross-matching, or blood bank testing protocols.

