import os
import urllib.parse
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from db import db, COMPATIBLE_DONORS_FOR_RECIPIENT, COMPATIBLE_RECIPIENTS_FOR_DONOR, get_compatible_donor_types, get_compatible_recipient_types

app = Flask(__name__)
app.config.from_object(Config)

# Context processor for templates
@app.context_processor
def inject_global_data():
    stats = db.get_stats()
    urgent_requests = db.get_blood_requests(status='open', urgency='critical', limit=3)
    return {
        'platform_stats': stats,
        'urgent_ticker': urgent_requests,
        'all_blood_groups': ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'],
        'is_supabase': db.use_supabase
    }

# ============================================================================
# WEB VIEW ROUTES
# ============================================================================

@app.route('/')
def index():
    recent_requests = db.get_blood_requests(status='open', limit=6)
    stats = db.get_stats()
    return render_template('index.html', recent_requests=recent_requests, stats=stats)

@app.route('/search')
def search():
    blood_group = request.args.get('blood_group', 'ALL')
    city = request.args.get('city', '').strip()
    match_compatible = request.args.get('compatible', 'true').lower() == 'true'
    available_only = request.args.get('available_only', 'true').lower() == 'true'
    user_lat = request.args.get('lat')
    user_lon = request.args.get('lon')

    compatible_with = blood_group if (match_compatible and blood_group != 'ALL') else None
    bg_filter = None if compatible_with else (blood_group if blood_group != 'ALL' else None)

    donors = db.get_donors(
        blood_group=bg_filter,
        city=city,
        available_only=available_only,
        compatible_with=compatible_with,
        user_lat=user_lat,
        user_lon=user_lon
    )

    compatible_list = get_compatible_donor_types(blood_group) if blood_group != 'ALL' else []

    return render_template(
        'search.html',
        donors=donors,
        selected_blood_group=blood_group,
        selected_city=city,
        match_compatible=match_compatible,
        available_only=available_only,
        user_lat=user_lat,
        user_lon=user_lon,
        compatible_list=compatible_list
    )

@app.route('/request-blood', methods=['GET', 'POST'])
def request_blood():
    if request.method == 'POST':
        data = {
            'patient_name': request.form.get('patient_name'),
            'blood_group': request.form.get('blood_group'),
            'units_needed': request.form.get('units_needed', 1),
            'hospital_name': request.form.get('hospital_name'),
            'city': request.form.get('city'),
            'hospital_address': request.form.get('hospital_address'),
            'urgency_level': request.form.get('urgency_level', 'urgent'),
            'contact_person': request.form.get('contact_person'),
            'contact_phone': request.form.get('contact_phone'),
            'additional_notes': request.form.get('additional_notes'),
            'latitude': request.form.get('latitude'),
            'longitude': request.form.get('longitude')
        }
        
        if not data['patient_name'] or not data['blood_group'] or not data['hospital_name'] or not data['contact_phone']:
            flash('Please fill in all required fields.', 'danger')
            return render_template('request_blood.html', form_data=data)
        
        created = db.create_blood_request(data)
        flash('Emergency blood request broadcasted successfully! Nearby donors can now respond.', 'success')
        return redirect(url_for('request_detail', request_id=created['id']))

    return render_template('request_blood.html', form_data={})

@app.route('/requests')
def requests_feed():
    status = request.args.get('status', 'ALL')
    urgency = request.args.get('urgency', 'ALL')
    city = request.args.get('city', '').strip()
    blood_group = request.args.get('blood_group', 'ALL')

    requests = db.get_blood_requests(
        status=status,
        urgency=urgency,
        city=city,
        blood_group=blood_group
    )

    return render_template(
        'requests_feed.html',
        requests=requests,
        selected_status=status,
        selected_urgency=urgency,
        selected_city=city,
        selected_blood_group=blood_group
    )

@app.route('/request/<request_id>')
def request_detail(request_id):
    req = db.get_request_by_id(request_id)
    if not req:
        flash('Blood request not found.', 'danger')
        return redirect(url_for('requests_feed'))

    # Fetch matching available donors nearby
    matching_donors = db.get_donors(
        compatible_with=req['blood_group'],
        city=req.get('city'),
        available_only=True,
        user_lat=req.get('latitude'),
        user_lon=req.get('longitude')
    )

    return render_template('request_detail.html', req=req, matching_donors=matching_donors)

@app.route('/request/<request_id>/update-status', methods=['POST'])
def update_status(request_id):
    new_status = request.form.get('status')
    if new_status in ['open', 'in_progress', 'fulfilled', 'cancelled']:
        db.update_request_status(request_id, new_status)
        flash(f'Request status updated to "{new_status.replace("_", " ").title()}".', 'success')
    return redirect(url_for('request_detail', request_id=request_id))

@app.route('/request/<request_id>/pledge', methods=['POST'])
def pledge_blood(request_id):
    req = db.get_request_by_id(request_id)
    if not req:
        flash('Request not found.', 'danger')
        return redirect(url_for('requests_feed'))

    pledge_data = {
        'request_id': request_id,
        'donor_name': request.form.get('donor_name'),
        'donor_phone': request.form.get('donor_phone'),
        'donor_blood_group': request.form.get('donor_blood_group'),
        'donor_id': request.form.get('donor_id'),
        'note': request.form.get('note')
    }

    if not pledge_data['donor_name'] or not pledge_data['donor_phone'] or not pledge_data['donor_blood_group']:
        flash('Please provide your name, phone number, and blood group to pledge.', 'danger')
        return redirect(url_for('request_detail', request_id=request_id))

    db.create_pledge(pledge_data)
    flash('Thank you! Your donation pledge has been submitted. The requester has been notified.', 'success')
    return redirect(url_for('request_detail', request_id=request_id))

@app.route('/register-donor', methods=['GET', 'POST'])
def register_donor():
    if request.method == 'POST':
        data = {
            'full_name': request.form.get('full_name'),
            'email': request.form.get('email'),
            'phone': request.form.get('phone'),
            'blood_group': request.form.get('blood_group'),
            'city': request.form.get('city'),
            'district': request.form.get('district'),
            'pincode': request.form.get('pincode'),
            'address': request.form.get('address'),
            'latitude': request.form.get('latitude'),
            'longitude': request.form.get('longitude'),
            'is_available': request.form.get('is_available') == 'on',
            'last_donated_date': request.form.get('last_donated_date')
        }

        if not data['full_name'] or not data['email'] or not data['phone'] or not data['blood_group'] or not data['city']:
            flash('Please complete all required fields.', 'danger')
            return render_template('donor_register.html', form_data=data)

        # Check existing donor by email
        existing = db.get_donor_by_email(data['email'])
        if existing:
            flash('A donor with this email address is already registered. Please check your dashboard.', 'warning')
            session['donor_email'] = data['email']
            return redirect(url_for('donor_dashboard'))

        created = db.register_donor(data)
        session['donor_email'] = created['email']
        flash('Welcome to BloodBridge! You are now registered as an emergency life-saver.', 'success')
        return redirect(url_for('donor_dashboard'))

    return render_template('donor_register.html', form_data={})

# ============================================================================
# USER AUTHENTICATION & BLOOD MATCH CREDENTIALS
# ============================================================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if session.get('user_id'):
        return redirect(url_for('user_profile'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        phone = request.form.get('phone', '').strip()
        blood_group = request.form.get('blood_group', '').strip().upper()
        city = request.form.get('city', '').strip()
        emergency_contact_name = request.form.get('emergency_contact_name', '').strip()
        emergency_contact_phone = request.form.get('emergency_contact_phone', '').strip()
        medical_notes = request.form.get('medical_notes', '').strip()
        is_donor = request.form.get('is_donor') == 'on'

        if not full_name or not email or not password or not blood_group:
            flash('Please fill in all required fields (Name, Email, Password, Blood Group).', 'error')
            return render_template('register.html', form_data=request.form)

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('register.html', form_data=request.form)

        if password != confirm_password:
            flash('Passwords do not match. Please verify your password.', 'error')
            return render_template('register.html', form_data=request.form)

        existing_user = db.get_user_by_email(email)
        if existing_user:
            flash('An account with this email address already exists. Please log in.', 'warning')
            return redirect(url_for('login', email=email))

        password_hash = generate_password_hash(password)
        user_data = {
            'full_name': full_name,
            'email': email,
            'password_hash': password_hash,
            'phone': phone,
            'blood_group': blood_group,
            'city': city,
            'emergency_contact_name': emergency_contact_name,
            'emergency_contact_phone': emergency_contact_phone,
            'medical_notes': medical_notes,
            'is_donor': is_donor
        }

        user = db.register_user(user_data)
        session['user_id'] = user['id']
        session['user_name'] = user['full_name']
        session['user_email'] = user['email']
        session['user_blood_group'] = user['blood_group']
        session['is_donor'] = bool(user.get('is_donor'))

        flash(f'Account created successfully! Welcome to BloodBridge, {full_name}.', 'success')
        return redirect(url_for('user_profile'))

    return render_template('register.html', form_data={})

@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('user_id'):
        return redirect(url_for('user_profile'))

    initial_email = request.args.get('email', '')
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Please provide both email address and password.', 'error')
            return render_template('login.html', email=email)

        user = db.get_user_by_email(email)
        if not user or not check_password_hash(user.get('password_hash', ''), password):
            flash('Invalid email or password. Please try again.', 'error')
            return render_template('login.html', email=email)

        session['user_id'] = user['id']
        session['user_name'] = user['full_name']
        session['user_email'] = user['email']
        session['user_blood_group'] = user['blood_group']
        session['is_donor'] = bool(user.get('is_donor'))

        flash(f'Welcome back, {user["full_name"]}!', 'success')
        next_url = request.args.get('next')
        return redirect(next_url or url_for('user_profile'))

    return render_template('login.html', email=initial_email)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    session.pop('user_email', None)
    session.pop('user_blood_group', None)
    session.pop('is_donor', None)
    session.pop('donor_email', None)
    flash('You have been logged out securely.', 'info')
    return redirect(url_for('index'))

@app.route('/profile', methods=['GET', 'POST'])
def user_profile():
    user_id = session.get('user_id')
    if not user_id:
        flash('Please log in to manage your blood match credentials and dashboard.', 'info')
        return redirect(url_for('login', next=url_for('user_profile')))

    user = db.get_user_by_id(user_id)
    if not user:
        session.clear()
        flash('Session expired. Please log in again.', 'info')
        return redirect(url_for('login'))

    if request.method == 'POST':
        update_data = {
            'full_name': request.form.get('full_name', user.get('full_name', '')),
            'phone': request.form.get('phone', user.get('phone', '')),
            'blood_group': request.form.get('blood_group', user.get('blood_group', '')),
            'city': request.form.get('city', user.get('city', '')),
            'emergency_contact_name': request.form.get('emergency_contact_name', ''),
            'emergency_contact_phone': request.form.get('emergency_contact_phone', ''),
            'medical_notes': request.form.get('medical_notes', ''),
            'is_donor': request.form.get('is_donor') == 'on'
        }
        user = db.update_user_credentials(user_id, update_data)
        session['user_name'] = user['full_name']
        session['user_blood_group'] = user['blood_group']
        session['is_donor'] = bool(user.get('is_donor'))
        flash('Your blood match credentials and medical emergency profile have been saved!', 'success')

    bg = user.get('blood_group', 'O+')
    can_receive_from = get_compatible_donor_types(bg)
    can_donate_to = get_compatible_recipient_types(bg)

    # Search & Filter controls inside Saved Matches
    search_bg = request.args.get('search_bg', '').strip().upper()
    search_area = request.args.get('search_area', '').strip()

    # 1. Automatic Matched Donors Who Can Donate to User
    filter_bg = search_bg if (search_bg and search_bg in can_receive_from) else None
    matched_donors = db.get_donors(
        blood_group=filter_bg,
        compatible_with=bg if not filter_bg else None,
        city=search_area if search_area else None,
        available_only=False
    )

    # Compute high compatibility, favourability score and direct action links
    user_city = (user.get('city') or '').strip().lower()
    for d in matched_donors:
        favourability_score = 0
        d_bg = d.get('blood_group', '')
        d_city = (d.get('city') or '').strip().lower()

        # Compatibility Scoring
        if d_bg == bg:
            favourability_score += 50
            d['compat_badge'] = f'⭐ 100% Exact Match ({d_bg})'
            d['compat_tag'] = 'Exact Match'
            d['compat_level'] = 'exact'
        elif d_bg == 'O-':
            favourability_score += 45
            d['compat_badge'] = '✨ Universal Life-Saver (O-)'
            d['compat_tag'] = 'Universal'
            d['compat_level'] = 'universal'
        else:
            favourability_score += 35
            d['compat_badge'] = f'⚡ High Compatibility ({d_bg})'
            d['compat_tag'] = 'Compatible'
            d['compat_level'] = 'compatible'

        # Availability Scoring
        if d.get('is_available') and not d.get('cooldown_active'):
            favourability_score += 35
            d['avail_badge'] = '🟢 Ready to Donate Now'
            d['is_ready_now'] = True
        elif d.get('is_available') and d.get('cooldown_active'):
            favourability_score += 10
            d['avail_badge'] = '🟡 In Cooldown'
            d['is_ready_now'] = False
        else:
            d['avail_badge'] = '⚪ Currently Paused'
            d['is_ready_now'] = False

        # Area / Proximity Scoring
        if user_city and d_city and (user_city in d_city or d_city in user_city):
            favourability_score += 25
            d['is_local'] = True
            d['area_badge'] = f'📍 Local ({d.get("city")})'
        else:
            d['is_local'] = False
            d['area_badge'] = f'📍 {d.get("city") or "Nearby"}'

        d['favourability_score'] = favourability_score

        # Direct Emergency Call & Message Links
        raw_phone = (d.get('phone') or '').strip()
        digits = ''.join(c for c in raw_phone if c.isdigit())
        if len(digits) == 10:
            digits = '91' + digits

        emergency_msg = (
            f"URGENT BLOOD REQUEST: Hello {d.get('full_name')}, I found your volunteer profile on BloodBridge. "
            f"We have an emergency need for {bg} blood in {user.get('city') or 'our area'}. "
            f"Are you available to donate? Please reply or contact {user.get('full_name')} at {user.get('phone')}."
        )
        d['whatsapp_url'] = f"https://wa.me/{digits}?text={urllib.parse.quote(emergency_msg)}" if digits else None
        d['call_url'] = f"tel:{raw_phone}" if raw_phone else None

    # Sort so top favourability / highest compatibility matches are presented first & fast
    matched_donors.sort(key=lambda item: item['favourability_score'], reverse=True)

    # 2. Active requests compatible with user's blood group (where user can donate)
    all_open = db.get_blood_requests(status='open', limit=30)
    matching_requests = [
        r for r in all_open
        if bg in r.get('compatible_donors', [])
    ]

    # User's own blood requests
    my_requests = db.get_user_requests(phone=user.get('phone'), contact_name=user.get('full_name'))

    # User's pledges
    my_pledges = db.get_user_pledges(phone=user.get('phone'), donor_name=user.get('full_name'))

    return render_template(
        'profile.html',
        user=user,
        can_receive_from=can_receive_from,
        can_donate_to=can_donate_to,
        matched_donors=matched_donors,
        matching_requests=matching_requests,
        my_requests=my_requests,
        my_pledges=my_pledges,
        search_bg=search_bg,
        search_area=search_area
    )

@app.route('/user/toggle-donor', methods=['POST'])
def user_toggle_donor():
    user_id = session.get('user_id')
    if not user_id:
        flash('Please log in first to manage your donor status.', 'info')
        return redirect(url_for('login'))

    user = db.get_user_by_id(user_id)
    if not user:
        return redirect(url_for('login'))

    new_status = not bool(user.get('is_donor'))
    db.update_user_credentials(user_id, {
        'full_name': user.get('full_name', ''),
        'phone': user.get('phone', ''),
        'blood_group': user.get('blood_group', ''),
        'city': user.get('city', ''),
        'emergency_contact_name': user.get('emergency_contact_name', ''),
        'emergency_contact_phone': user.get('emergency_contact_phone', ''),
        'medical_notes': user.get('medical_notes', ''),
        'is_donor': new_status
    })
    session['is_donor'] = new_status

    if new_status:
        flash('🎉 You are now an active volunteer blood donor! Thank you for helping save lives.', 'success')
    else:
        flash('Your volunteer donor status is now paused. You can reactivate anytime.', 'info')

    return redirect(url_for('user_profile'))

@app.route('/donor/dashboard', methods=['GET', 'POST'])
def donor_dashboard():
    donor = None
    email = session.get('donor_email')

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        if email:
            session['donor_email'] = email

    if email:
        donor = db.get_donor_by_email(email)

    matching_requests = []
    compatible_recipients = []
    if donor:
        compatible_recipients = get_compatible_recipient_types(donor['blood_group'])
        # Find active requests where donor's blood type can donate
        all_open = db.get_blood_requests(status='open', limit=30)
        matching_requests = [
            r for r in all_open 
            if donor['blood_group'] in r['compatible_donors']
        ]

    return render_template(
        'donor_dashboard.html',
        donor=donor,
        matching_requests=matching_requests,
        compatible_recipients=compatible_recipients
    )

@app.route('/donor/toggle-availability', methods=['POST'])
def toggle_availability():
    donor_id = request.form.get('donor_id')
    new_avail = request.form.get('is_available') == 'true'
    if donor_id:
        db.update_donor_availability(donor_id, new_avail)
        flash('Your donor availability status was updated.', 'success')
    return redirect(url_for('donor_dashboard'))

@app.route('/compatibility')
def compatibility():
    return render_template(
        'compatibility.html',
        matrix_recipients=COMPATIBLE_DONORS_FOR_RECIPIENT,
        matrix_donors=COMPATIBLE_RECIPIENTS_FOR_DONOR
    )

@app.route('/setup')
def setup_guide():
    return render_template('setup.html')

# ============================================================================
# REST API ENDPOINTS
# ============================================================================

@app.route('/api/stats')
def api_stats():
    return jsonify(db.get_stats())

@app.route('/api/donors', methods=['GET'])
def api_donors():
    blood_group = request.args.get('blood_group')
    city = request.args.get('city')
    compatible_with = request.args.get('compatible_with')
    available_only = request.args.get('available_only', 'true').lower() == 'true'
    lat = request.args.get('lat')
    lon = request.args.get('lon')

    donors = db.get_donors(
        blood_group=blood_group,
        city=city,
        available_only=available_only,
        compatible_with=compatible_with,
        user_lat=lat,
        user_lon=lon
    )
    return jsonify({'success': True, 'count': len(donors), 'data': donors})

@app.route('/api/requests', methods=['GET'])
def api_requests():
    status = request.args.get('status')
    urgency = request.args.get('urgency')
    city = request.args.get('city')
    blood_group = request.args.get('blood_group')
    requests = db.get_blood_requests(status=status, urgency=urgency, city=city, blood_group=blood_group)
    return jsonify({'success': True, 'count': len(requests), 'data': requests})

@app.route('/api/requests', methods=['POST'])
def api_create_request():
    data = request.get_json(force=True)
    if not data or not data.get('patient_name') or not data.get('blood_group') or not data.get('contact_phone'):
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400
    
    created = db.create_blood_request(data)
    return jsonify({'success': True, 'data': created}), 201

@app.route('/api/compatibility/<blood_group>')
def api_compatibility(blood_group):
    bg = blood_group.upper()
    can_donate_to = get_compatible_recipient_types(bg)
    can_receive_from = get_compatible_donor_types(bg)
    return jsonify({
        'blood_group': bg,
        'can_donate_to': can_donate_to,
        'can_receive_from': can_receive_from
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting BloodBridge Emergency Platform on http://127.0.0.1:{port}")
    app.run(host='127.0.0.1', port=port, debug=True)

