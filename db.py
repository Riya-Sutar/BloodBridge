import os
import math
import uuid
import sqlite3
from datetime import datetime, date
from config import Config

# Try importing Supabase
try:
    from supabase import create_client, Client
except ImportError:
    create_client = None
    Client = None

# ============================================================================
# Blood Compatibility Rules
# ============================================================================

# Who can RECEIVE from whom: recipient -> list of valid donor types
COMPATIBLE_DONORS_FOR_RECIPIENT = {
    'A+': ['A+', 'A-', 'O+', 'O-'],
    'A-': ['A-', 'O-'],
    'B+': ['B+', 'B-', 'O+', 'O-'],
    'B-': ['B-', 'O-'],
    'AB+': ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'],
    'AB-': ['AB-', 'A-', 'B-', 'O-'],
    'O+': ['O+', 'O-'],
    'O-': ['O-']
}

# Who can DONATE to whom: donor -> list of valid recipient types
COMPATIBLE_RECIPIENTS_FOR_DONOR = {
    'O-': ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'],
    'O+': ['O+', 'A+', 'B+', 'AB+'],
    'A-': ['A-', 'A+', 'AB-', 'AB+'],
    'A+': ['A+', 'AB+'],
    'B-': ['B-', 'B+', 'AB-', 'AB+'],
    'B+': ['B+', 'AB+'],
    'AB-': ['AB-', 'AB+'],
    'AB+': ['AB+']
}

def get_compatible_donor_types(recipient_blood_group):
    """Return list of blood groups that can donate to this recipient."""
    return COMPATIBLE_DONORS_FOR_RECIPIENT.get(recipient_blood_group, [recipient_blood_group])

def get_compatible_recipient_types(donor_blood_group):
    """Return list of blood groups that can receive from this donor."""
    return COMPATIBLE_RECIPIENTS_FOR_DONOR.get(donor_blood_group, [donor_blood_group])

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate great-circle distance between two points in km."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    try:
        lat1, lon1, lat2, lon2 = map(float, [lat1, lon1, lat2, lon2])
    except (ValueError, TypeError):
        return None
    
    R = 6371.0 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 1)

# ============================================================================
# Database Client Manager
# ============================================================================

class Database:
    def __init__(self):
        self.use_supabase = False
        self.supabase_client = None
        
        if Config.IS_SUPABASE_CONFIGURED and create_client:
            try:
                self.supabase_client = create_client(Config.SUPABASE_URL, Config.SUPABASE_KEY)
                # Test quick connection
                self.supabase_client.table('donors').select('id', count='exact').limit(1).execute()
                self.use_supabase = True
                print("[+] Successfully connected to live Supabase backend.")
            except Exception as e:
                print(f"! Warning: Failed to connect to Supabase ({e}). Falling back to local database.")
                self.use_supabase = False
        
        # Always initialize local fallback tables
        self._init_sqlite()

    def _get_sqlite_conn(self):
        conn = sqlite3.connect(Config.SQLITE_DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sqlite(self):
        """Initialize SQLite tables and seeds if not already done."""
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            phone TEXT,
            blood_group TEXT NOT NULL,
            city TEXT,
            emergency_contact_name TEXT,
            emergency_contact_phone TEXT,
            medical_notes TEXT,
            is_donor INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS donors (
            id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            city TEXT NOT NULL,
            district TEXT,
            pincode TEXT,
            address TEXT,
            latitude REAL,
            longitude REAL,
            is_available INTEGER DEFAULT 1,
            last_donated_date TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS blood_requests (
            id TEXT PRIMARY KEY,
            patient_name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            units_needed INTEGER NOT NULL DEFAULT 1,
            hospital_name TEXT NOT NULL,
            city TEXT NOT NULL,
            hospital_address TEXT,
            urgency_level TEXT NOT NULL DEFAULT 'urgent',
            status TEXT NOT NULL DEFAULT 'open',
            contact_person TEXT NOT NULL,
            contact_phone TEXT NOT NULL,
            additional_notes TEXT,
            latitude REAL,
            longitude REAL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS pledges (
            id TEXT PRIMARY KEY,
            request_id TEXT NOT NULL,
            donor_id TEXT,
            donor_name TEXT NOT NULL,
            donor_phone TEXT NOT NULL,
            donor_blood_group TEXT NOT NULL,
            pledge_status TEXT DEFAULT 'pledged',
            note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (request_id) REFERENCES blood_requests(id) ON DELETE CASCADE,
            FOREIGN KEY (donor_id) REFERENCES donors(id) ON DELETE SET NULL
        );
        ''')

        # Check if donors table is empty, seed initial records
        cursor.execute("SELECT COUNT(*) FROM donors")
        count = cursor.fetchone()[0]
        if count == 0:
            seed_donors = [
                (str(uuid.uuid4()), 'Dr. Rajesh Sharma', 'rajesh.sharma@example.com', '+919876543210', 'O-', 'New Delhi', 'Central Delhi', '110001', 'Connaught Place', 28.6139, 77.2090, 1, '2026-06-15'),
                (str(uuid.uuid4()), 'Priya Sundaram', 'priya.sundaram@example.com', '+919812345678', 'A+', 'Mumbai', 'Bandra West', '400050', 'Hill Road', 19.0596, 72.8295, 1, '2026-08-10'),
                (str(uuid.uuid4()), 'Amit Verma', 'amit.verma@example.com', '+919823456789', 'B+', 'Bengaluru', 'Indiranagar', '560038', '100ft Road', 12.9784, 77.6408, 1, '2026-05-20'),
                (str(uuid.uuid4()), 'Ananya Patel', 'ananya.p@example.com', '+919834567890', 'O+', 'New Delhi', 'Saket', '110017', 'Press Enclave Road', 28.5244, 77.2185, 1, '2026-09-01'),
                (str(uuid.uuid4()), 'Rahul Nair', 'rahul.nair@example.com', '+919845678901', 'AB+', 'Bengaluru', 'Koramangala', '560034', '80ft Road 4th Block', 12.9352, 77.6245, 1, '2026-07-22'),
                (str(uuid.uuid4()), 'Sneha Roy', 'sneha.roy@example.com', '+919856789012', 'A-', 'Kolkata', 'Park Street', '700016', 'Park Street Area', 22.5512, 88.3524, 1, '2026-08-30'),
                (str(uuid.uuid4()), 'Karan Malhotra', 'karan.m@example.com', '+919867890123', 'O+', 'Mumbai', 'Colaba', '400005', 'Shahid Bhagat Singh Rd', 18.9150, 72.8258, 0, '2026-10-15'),
                (str(uuid.uuid4()), 'Pooja Hegde', 'pooja.hegde@example.com', '+919877712345', 'B-', 'New Delhi', 'Dwarka', '110075', 'Sector 10', 28.5823, 77.0500, 1, '2026-07-10'),
                (str(uuid.uuid4()), 'Vikram Rathore', 'vikram.r@example.com', '+919888823456', 'AB-', 'Bengaluru', 'Whitefield', '560066', 'ITPB Main Rd', 12.9698, 77.7500, 1, '2026-06-01')
            ]
            cursor.executemany('''
                INSERT INTO donors (id, full_name, email, phone, blood_group, city, district, pincode, address, latitude, longitude, is_available, last_donated_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', seed_donors)

            seed_requests = [
                (str(uuid.uuid4()), 'Sunita Devi', 'O-', 2, 'AIIMS Emergency Ward', 'New Delhi', 'Ansari Nagar, New Delhi', 'critical', 'open', 'Dr. Mehra', '+919811122233', 'Immediate requirement for emergency cardiac surgery', 28.5672, 77.2100, datetime.now().isoformat()),
                (str(uuid.uuid4()), 'Mohammed Irfan', 'A+', 3, 'Lilavati Hospital', 'Mumbai', 'A-791, Bandra Reclamation, Mumbai', 'urgent', 'open', 'Sarah Irfan', '+919822233344', 'Accident trauma patient, requires whole blood & platelets', 19.0514, 72.8290, datetime.now().isoformat()),
                (str(uuid.uuid4()), 'Kavita Rao', 'B+', 1, 'Manipal Hospital', 'Bengaluru', '98 HAL Airport Rd, Kodihalli, Bengaluru', 'standard', 'open', 'Kiran Rao', '+919833344455', 'Scheduled transfusion therapy for thalassemia patient', 12.9592, 77.6476, datetime.now().isoformat()),
                (str(uuid.uuid4()), 'Gurpreet Singh', 'O+', 2, 'Safdarjung Hospital', 'New Delhi', 'Ring Road, New Delhi', 'urgent', 'open', 'Harpreet Singh', '+919844455566', 'Severe dengue with dropping platelet count, replacement donors needed', 28.5700, 77.2070, datetime.now().isoformat())
            ]
            cursor.executemany('''
                INSERT INTO blood_requests (id, patient_name, blood_group, units_needed, hospital_name, city, hospital_address, urgency_level, status, contact_person, contact_phone, additional_notes, latitude, longitude, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', seed_requests)

            conn.commit()
        conn.close()

    # -------------------------------------------------------------------------
    # DONORS API
    # -------------------------------------------------------------------------

    def get_donors(self, blood_group=None, city=None, available_only=True, compatible_with=None, user_lat=None, user_lon=None):
        """Retrieve donors matching filters, compatibility rules and sort by distance."""
        donors = []
        
        # Determine target blood groups
        target_groups = None
        if compatible_with:
            target_groups = get_compatible_donor_types(compatible_with)
        elif blood_group and blood_group != 'ALL':
            target_groups = [blood_group]

        if self.use_supabase:
            try:
                query = self.supabase_client.table('donors').select('*')
                if available_only:
                    query = query.eq('is_available', True)
                if target_groups:
                    query = query.in_('blood_group', target_groups)
                if city and city.strip():
                    query = query.ilike('city', f'%{city.strip()}%')
                
                resp = query.execute()
                donors = resp.data or []
                if not donors:
                    donors = self._get_donors_sqlite(target_groups, city, available_only)
            except Exception as e:
                print(f"Supabase error fetching donors: {e}")
                donors = self._get_donors_sqlite(target_groups, city, available_only)
        else:
            donors = self._get_donors_sqlite(target_groups, city, available_only)

        # Add distance and eligibility calculation
        for d in donors:
            # Ensure boolean
            d['is_available'] = bool(d.get('is_available', 1))
            
            # Check donation cooldown (minimum 90 days between whole blood donations)
            d['cooldown_active'] = False
            d['days_since_last_donation'] = None
            if d.get('last_donated_date'):
                try:
                    last_date = datetime.strptime(str(d['last_donated_date'])[:10], '%Y-%m-%d').date()
                    delta_days = (date.today() - last_date).days
                    d['days_since_last_donation'] = delta_days
                    if delta_days < 90:
                        d['cooldown_active'] = True
                except Exception:
                    pass

            # Calculate distance if user lat/lon provided
            if user_lat is not None and user_lon is not None and d.get('latitude') and d.get('longitude'):
                dist = haversine_distance(user_lat, user_lon, d['latitude'], d['longitude'])
                d['distance_km'] = dist
            else:
                d['distance_km'] = None

        # Sort by distance if available, otherwise by availability and name
        if user_lat is not None and user_lon is not None:
            donors.sort(key=lambda x: (x['distance_km'] is None, x['distance_km'] or 999999))
        else:
            donors.sort(key=lambda x: (not x['is_available'], x['full_name']))

        return donors

    def _get_donors_sqlite(self, target_groups, city, available_only):
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        
        query = "SELECT * FROM donors WHERE 1=1"
        params = []
        
        if available_only:
            query += " AND is_available = 1"
        if target_groups:
            placeholders = ','.join(['?'] * len(target_groups))
            query += f" AND blood_group IN ({placeholders})"
            params.extend(target_groups)
        if city and city.strip():
            query += " AND (city LIKE ? OR district LIKE ?)"
            c_val = f"%{city.strip()}%"
            params.extend([c_val, c_val])
            
        cursor.execute(query, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_donor_by_id(self, donor_id):
        if self.use_supabase:
            try:
                resp = self.supabase_client.table('donors').select('*').eq('id', donor_id).single().execute()
                return resp.data
            except Exception:
                pass
        
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM donors WHERE id = ?", (donor_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_donor_by_email(self, email):
        if not email:
            return None
        email = email.strip().lower()
        if self.use_supabase:
            try:
                resp = self.supabase_client.table('donors').select('*').ilike('email', email).execute()
                if resp.data:
                    return resp.data[0]
            except Exception:
                pass
        
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM donors WHERE LOWER(email) = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def register_donor(self, data):
        new_id = str(uuid.uuid4())
        record = {
            'id': new_id,
            'full_name': data.get('full_name', '').strip(),
            'email': data.get('email', '').strip().lower(),
            'phone': data.get('phone', '').strip(),
            'blood_group': data.get('blood_group', '').strip().upper(),
            'city': data.get('city', '').strip(),
            'district': data.get('district', '').strip(),
            'pincode': data.get('pincode', '').strip(),
            'address': data.get('address', '').strip(),
            'latitude': float(data.get('latitude')) if data.get('latitude') else None,
            'longitude': float(data.get('longitude')) if data.get('longitude') else None,
            'is_available': 1 if data.get('is_available', True) else 0,
            'last_donated_date': data.get('last_donated_date') or None,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        if self.use_supabase:
            try:
                sb_record = dict(record)
                sb_record['is_available'] = bool(record['is_available'])
                resp = self.supabase_client.table('donors').insert(sb_record).execute()
                if resp.data:
                    return resp.data[0]
            except Exception as e:
                print(f"Supabase register error: {e}, falling back to local SQLite.")

        # Local SQLite insert
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO donors (id, full_name, email, phone, blood_group, city, district, pincode, address, latitude, longitude, is_available, last_donated_date, created_at, updated_at)
            VALUES (:id, :full_name, :email, :phone, :blood_group, :city, :district, :pincode, :address, :latitude, :longitude, :is_available, :last_donated_date, :created_at, :updated_at)
        ''', record)
        conn.commit()
        conn.close()
        return record

    def update_donor_availability(self, donor_id, is_available):
        is_avail_bool = bool(is_available)
        is_avail_int = 1 if is_avail_bool else 0
        now_str = datetime.now().isoformat()

        if self.use_supabase:
            try:
                self.supabase_client.table('donors').update({
                    'is_available': is_avail_bool,
                    'updated_at': now_str
                }).eq('id', donor_id).execute()
            except Exception as e:
                print(f"Supabase update error: {e}")

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("UPDATE donors SET is_available = ?, updated_at = ? WHERE id = ?", (is_avail_int, now_str, donor_id))
        conn.commit()
        conn.close()
        return True

    # -------------------------------------------------------------------------
    # BLOOD REQUESTS API
    # -------------------------------------------------------------------------

    def create_blood_request(self, data):
        new_id = str(uuid.uuid4())
        record = {
            'id': new_id,
            'patient_name': data.get('patient_name', '').strip(),
            'blood_group': data.get('blood_group', '').strip().upper(),
            'units_needed': int(data.get('units_needed', 1)),
            'hospital_name': data.get('hospital_name', '').strip(),
            'city': data.get('city', '').strip(),
            'hospital_address': data.get('hospital_address', '').strip(),
            'urgency_level': data.get('urgency_level', 'urgent').strip().lower(),
            'status': 'open',
            'contact_person': data.get('contact_person', '').strip(),
            'contact_phone': data.get('contact_phone', '').strip(),
            'additional_notes': data.get('additional_notes', '').strip(),
            'latitude': float(data.get('latitude')) if data.get('latitude') else None,
            'longitude': float(data.get('longitude')) if data.get('longitude') else None,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        if self.use_supabase:
            try:
                resp = self.supabase_client.table('blood_requests').insert(record).execute()
                if resp.data:
                    return resp.data[0]
            except Exception as e:
                print(f"Supabase create request error: {e}, falling back to local SQLite.")

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO blood_requests (id, patient_name, blood_group, units_needed, hospital_name, city, hospital_address, urgency_level, status, contact_person, contact_phone, additional_notes, latitude, longitude, created_at, updated_at)
            VALUES (:id, :patient_name, :blood_group, :units_needed, :hospital_name, :city, :hospital_address, :urgency_level, :status, :contact_person, :contact_phone, :additional_notes, :latitude, :longitude, :created_at, :updated_at)
        ''', record)
        conn.commit()
        conn.close()
        return record

    def get_blood_requests(self, status=None, urgency=None, city=None, blood_group=None, limit=50):
        requests = []
        if self.use_supabase:
            try:
                query = self.supabase_client.table('blood_requests').select('*').order('created_at', desc=True)
                if status and status != 'ALL':
                    query = query.eq('status', status)
                if urgency and urgency != 'ALL':
                    query = query.eq('urgency_level', urgency)
                if city and city.strip():
                    query = query.ilike('city', f'%{city.strip()}%')
                if blood_group and blood_group != 'ALL':
                    query = query.eq('blood_group', blood_group)
                if limit:
                    query = query.limit(limit)
                resp = query.execute()
                requests = resp.data or []
                if not requests:
                    requests = self._get_requests_sqlite(status, urgency, city, blood_group, limit)
            except Exception as e:
                print(f"Supabase requests error: {e}")
                requests = self._get_requests_sqlite(status, urgency, city, blood_group, limit)
        else:
            requests = self._get_requests_sqlite(status, urgency, city, blood_group, limit)

        # Attach pledge count and compatible donor groups
        for r in requests:
            r['compatible_donors'] = get_compatible_donor_types(r['blood_group'])
            r['pledge_count'] = len(self.get_pledges_for_request(r['id']))

        return requests

    def _get_requests_sqlite(self, status, urgency, city, blood_group, limit):
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        query = "SELECT * FROM blood_requests WHERE 1=1"
        params = []
        if status and status != 'ALL':
            query += " AND status = ?"
            params.append(status)
        if urgency and urgency != 'ALL':
            query += " AND urgency_level = ?"
            params.append(urgency)
        if city and city.strip():
            query += " AND city LIKE ?"
            params.append(f"%{city.strip()}%")
        if blood_group and blood_group != 'ALL':
            query += " AND blood_group = ?"
            params.append(blood_group)
        
        query += " ORDER BY CASE urgency_level WHEN 'critical' THEN 1 WHEN 'urgent' THEN 2 ELSE 3 END, created_at DESC"
        if limit:
            query += f" LIMIT {limit}"

        cursor.execute(query, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_request_by_id(self, request_id):
        req = None
        if self.use_supabase:
            try:
                resp = self.supabase_client.table('blood_requests').select('*').eq('id', request_id).single().execute()
                req = resp.data
            except Exception:
                pass
        
        if not req:
            conn = self._get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM blood_requests WHERE id = ?", (request_id,))
            row = cursor.fetchone()
            conn.close()
            req = dict(row) if row else None

        if req:
            req['compatible_donors'] = get_compatible_donor_types(req['blood_group'])
            req['pledges'] = self.get_pledges_for_request(request_id)
        return req

    def update_request_status(self, request_id, new_status):
        now_str = datetime.now().isoformat()
        if self.use_supabase:
            try:
                self.supabase_client.table('blood_requests').update({
                    'status': new_status,
                    'updated_at': now_str
                }).eq('id', request_id).execute()
            except Exception as e:
                print(f"Supabase update request status error: {e}")

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("UPDATE blood_requests SET status = ?, updated_at = ? WHERE id = ?", (new_status, now_str, request_id))
        conn.commit()
        conn.close()
        return True

    # -------------------------------------------------------------------------
    # PLEDGES / RESPONSES API
    # -------------------------------------------------------------------------

    def create_pledge(self, data):
        new_id = str(uuid.uuid4())
        record = {
            'id': new_id,
            'request_id': data.get('request_id'),
            'donor_id': data.get('donor_id') or None,
            'donor_name': data.get('donor_name', '').strip(),
            'donor_phone': data.get('donor_phone', '').strip(),
            'donor_blood_group': data.get('donor_blood_group', '').strip().upper(),
            'pledge_status': 'pledged',
            'note': data.get('note', '').strip(),
            'created_at': datetime.now().isoformat()
        }

        if self.use_supabase:
            try:
                resp = self.supabase_client.table('pledges').insert(record).execute()
                # Update request status to in_progress if currently open
                self.supabase_client.table('blood_requests').update({'status': 'in_progress'}).eq('id', data.get('request_id')).eq('status', 'open').execute()
                if resp.data:
                    return resp.data[0]
            except Exception as e:
                print(f"Supabase create pledge error: {e}")

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO pledges (id, request_id, donor_id, donor_name, donor_phone, donor_blood_group, pledge_status, note, created_at)
            VALUES (:id, :request_id, :donor_id, :donor_name, :donor_phone, :donor_blood_group, :pledge_status, :note, :created_at)
        ''', record)
        # Update request status to in_progress if currently open
        cursor.execute("UPDATE blood_requests SET status = 'in_progress' WHERE id = ? AND status = 'open'", (data.get('request_id'),))
        conn.commit()
        conn.close()
        return record

    def get_pledges_for_request(self, request_id):
        if self.use_supabase:
            try:
                resp = self.supabase_client.table('pledges').select('*').eq('request_id', request_id).order('created_at', desc=True).execute()
                return resp.data or []
            except Exception:
                pass
        
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pledges WHERE request_id = ? ORDER BY created_at DESC", (request_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    # -------------------------------------------------------------------------
    # PLATFORM STATS
    # -------------------------------------------------------------------------

    def get_stats(self):
        """Aggregate counts for hero section & analytics."""
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM donors WHERE is_available = 1")
        active_donors = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM donors")
        total_donors = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM blood_requests WHERE status IN ('open', 'in_progress')")
        active_requests = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM blood_requests WHERE status = 'fulfilled'")
        fulfilled_requests = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM pledges")
        total_pledges = cursor.fetchone()[0]

        conn.close()

        if self.use_supabase:
            try:
                d_resp = self.supabase_client.table('donors').select('id', count='exact').execute()
                if d_resp.count is not None:
                    total_donors = d_resp.count
                r_resp = self.supabase_client.table('blood_requests').select('id', count='exact').in_('status', ['open', 'in_progress']).execute()
                if r_resp.count is not None:
                    active_requests = r_resp.count
                f_resp = self.supabase_client.table('blood_requests').select('id', count='exact').eq('status', 'fulfilled').execute()
                if f_resp.count is not None:
                    fulfilled_requests = f_resp.count
            except Exception:
                pass

        return {
            'active_donors': active_donors,
            'total_donors': total_donors,
            'active_requests': active_requests,
            'fulfilled_requests': fulfilled_requests,
            'total_pledges': total_pledges,
            'is_supabase': self.use_supabase
        }

    # ========================================================================
    # User Account & Blood Match Credentials Management
    # ========================================================================

    def register_user(self, data):
        """Register a new user account with blood match credentials."""
        user_id = str(uuid.uuid4())
        record = {
            'id': user_id,
            'full_name': data.get('full_name', '').strip(),
            'email': data.get('email', '').strip().lower(),
            'password_hash': data.get('password_hash', ''),
            'phone': data.get('phone', '').strip(),
            'blood_group': data.get('blood_group', '').strip().upper(),
            'city': data.get('city', '').strip(),
            'emergency_contact_name': data.get('emergency_contact_name', '').strip(),
            'emergency_contact_phone': data.get('emergency_contact_phone', '').strip(),
            'medical_notes': data.get('medical_notes', '').strip(),
            'is_donor': 1 if data.get('is_donor') else 0,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        # Try inserting into Supabase users table
        if self.use_supabase:
            try:
                sb_record = dict(record)
                sb_record['is_donor'] = bool(record['is_donor'])
                resp = self.supabase_client.table('users').insert(sb_record).execute()
                if resp.data:
                    # Also register in donors table if is_donor is checked
                    if record['is_donor']:
                        self._sync_donor_from_user(record)
                    return resp.data[0]
            except Exception as e:
                print(f"Supabase users table insert ({e}), saving to local SQLite.")

        # Local SQLite insert
        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (id, full_name, email, password_hash, phone, blood_group, city, 
                              emergency_contact_name, emergency_contact_phone, medical_notes, 
                              is_donor, created_at, updated_at)
            VALUES (:id, :full_name, :email, :password_hash, :phone, :blood_group, :city,
                    :emergency_contact_name, :emergency_contact_phone, :medical_notes,
                    :is_donor, :created_at, :updated_at)
        ''', record)
        conn.commit()
        conn.close()

        if record['is_donor']:
            self._sync_donor_from_user(record)

        return record

    def _sync_donor_from_user(self, user_record):
        """Synchronize user profile to donors directory so they appear in search."""
        existing_donor = self.get_donor_by_email(user_record['email'])
        if not existing_donor:
            self.register_donor({
                'full_name': user_record['full_name'],
                'email': user_record['email'],
                'phone': user_record['phone'],
                'blood_group': user_record['blood_group'],
                'city': user_record['city'],
                'is_available': True
            })

    def get_user_by_email(self, email):
        """Retrieve user by email address."""
        if not email:
            return None
        clean_email = email.strip().lower()

        if self.use_supabase:
            try:
                resp = self.supabase_client.table('users').select('*').ilike('email', clean_email).execute()
                if resp.data and len(resp.data) > 0:
                    return resp.data[0]
            except Exception:
                pass

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (clean_email,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_user_by_id(self, user_id):
        """Retrieve user by unique ID."""
        if not user_id:
            return None

        if self.use_supabase:
            try:
                resp = self.supabase_client.table('users').select('*').eq('id', user_id).single().execute()
                if resp.data:
                    return resp.data
            except Exception:
                pass

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_user_credentials(self, user_id, data):
        """Update user profile and blood match credentials."""
        now_str = datetime.now().isoformat()
        is_donor_val = 1 if data.get('is_donor') else 0
        is_donor_bool = bool(is_donor_val)

        updates = {
            'full_name': data.get('full_name', '').strip(),
            'phone': data.get('phone', '').strip(),
            'blood_group': data.get('blood_group', '').strip().upper(),
            'city': data.get('city', '').strip(),
            'emergency_contact_name': data.get('emergency_contact_name', '').strip(),
            'emergency_contact_phone': data.get('emergency_contact_phone', '').strip(),
            'medical_notes': data.get('medical_notes', '').strip(),
            'is_donor': is_donor_val,
            'updated_at': now_str
        }

        if self.use_supabase:
            try:
                sb_updates = dict(updates)
                sb_updates['is_donor'] = is_donor_bool
                self.supabase_client.table('users').update(sb_updates).eq('id', user_id).execute()
            except Exception as e:
                print(f"Supabase user update note: {e}")

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        params = dict(updates)
        params['id'] = user_id
        cursor.execute('''
            UPDATE users SET 
                full_name = :full_name,
                phone = :phone,
                blood_group = :blood_group,
                city = :city,
                emergency_contact_name = :emergency_contact_name,
                emergency_contact_phone = :emergency_contact_phone,
                medical_notes = :medical_notes,
                is_donor = :is_donor,
                updated_at = :updated_at
            WHERE id = :id
        ''', params)
        conn.commit()
        conn.close()

        # Update donor record if available
        user = self.get_user_by_id(user_id)
        if user and user.get('email'):
            existing_donor = self.get_donor_by_email(user['email'])
            if existing_donor:
                self.update_donor_availability(existing_donor['id'], is_donor_bool)
            elif is_donor_bool:
                self._sync_donor_from_user(user)

        return self.get_user_by_id(user_id)

    def get_user_requests(self, phone, contact_name=None):
        """Get blood requests created by a specific user by phone or name."""
        all_requests = self.get_blood_requests(limit=50)
        user_requests = []
        clean_phone = (phone or '').strip()
        clean_name = (contact_name or '').strip().lower()

        for req in all_requests:
            req_phone = (req.get('contact_phone') or '').strip()
            req_contact = (req.get('contact_person') or '').strip().lower()
            if (clean_phone and clean_phone in req_phone) or (clean_name and clean_name == req_contact):
                user_requests.append(req)
        return user_requests

    def get_user_pledges(self, phone, donor_name=None):
        """Get donation pledges made by a specific user by phone or name."""
        clean_phone = (phone or '').strip()
        clean_name = (donor_name or '').strip().lower()
        pledges = []

        if self.use_supabase:
            try:
                resp = self.supabase_client.table('pledges').select('*').order('created_at', desc=True).execute()
                for p in (resp.data or []):
                    p_phone = (p.get('donor_phone') or '').strip()
                    p_name = (p.get('donor_name') or '').strip().lower()
                    if (clean_phone and clean_phone in p_phone) or (clean_name and clean_name == p_name):
                        pledges.append(p)
                return pledges
            except Exception:
                pass

        conn = self._get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pledges ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()

        for r in rows:
            p = dict(r)
            p_phone = (p.get('donor_phone') or '').strip()
            p_name = (p.get('donor_name') or '').strip().lower()
            if (clean_phone and clean_phone in p_phone) or (clean_name and clean_name == p_name):
                pledges.append(p)
        return pledges

# Global database instance
db = Database()

