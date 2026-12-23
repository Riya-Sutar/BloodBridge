with open('build_full_report.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find the target lines
start_idx = None
end_idx = None
for i, line in enumerate(lines):
    if 'The database schema enforces strict referential integrity' in line:
        start_idx = i
    if start_idx is not None and 'add_sec_header("3.5 Chapter Summary")' in line:
        end_idx = i
        break

if start_idx is not None and end_idx is not None:
    new_lines = [
        '    add_subsec_header("3.4.2 Database Schema Specification & Relational Constraints")\n',
        '    add_p("The database schema is engineered to ensure strict referential integrity, eliminate data redundancy, and support sub-millisecond query execution across high-concurrency emergency requests. The system architecture coordinates four primary relational entities:")\n',
        '    add_p("• 1. Relation USERS (Authentication & Medical Credential Management):")\n',
        '    add_p("   - Primary Key: id (UUID, Auto-generated default)\\n" \\\n',
        '          "   - Attributes: full_name VARCHAR(120), email VARCHAR(150) UNIQUE, password_hash VARCHAR(255), phone VARCHAR(20), blood_group VARCHAR(5) CHECK, city VARCHAR(100), emergency_contact_name VARCHAR(120), emergency_contact_phone VARCHAR(20), medical_notes TEXT, is_donor BOOLEAN DEFAULT FALSE, created_at/updated_at TIMESTAMP WITH TIME ZONE\\n" \\\n',
        '          "   - Purpose: Stores persistent citizen profiles, cryptographic PBKDF2/SHA-256 hashed credentials, personal emergency contacts, and blood match passports.")\n',
        '    add_p("• 2. Relation DONORS (Geospatial Volunteer Directory):")\n',
        '    add_p("   - Primary Key: id (UUID, Auto-generated default)\\n" \\\n',
        '          "   - Attributes: full_name VARCHAR(120), email VARCHAR(150) UNIQUE, phone VARCHAR(20), blood_group VARCHAR(5) CHECK, city VARCHAR(100), district VARCHAR(100), pincode VARCHAR(20), latitude/longitude DOUBLE PRECISION, is_available BOOLEAN DEFAULT TRUE, last_donated_date DATE, created_at/updated_at TIMESTAMP WITH TIME ZONE\\n" \\\n',
        '          "   - Indexes: B-tree indexes on blood_group, city, and is_available for instant geospatial and biological triage\\n" \\\n',
        '          "   - Purpose: Serves as the primary real-time directory for emergency donor searches and distance computations.")\n',
        '    add_p("• 3. Relation BLOOD_REQUESTS (Emergency Hospital Requirements):")\n',
        '    add_p("   - Primary Key: id (UUID, Auto-generated default)\\n" \\\n',
        '          "   - Attributes: patient_name VARCHAR(120), blood_group VARCHAR(5) CHECK, units_needed INT CHECK (>0), hospital_name VARCHAR(150), city VARCHAR(100), hospital_address TEXT, urgency_level VARCHAR(20) CHECK, status VARCHAR(20) CHECK, contact_person VARCHAR(120), contact_phone VARCHAR(20), additional_notes TEXT, created_at/updated_at TIMESTAMP WITH TIME ZONE\\n" \\\n',
        '          "   - Indexes: B-tree indexes on status, city, and urgency_level\\n" \\\n',
        '          "   - Purpose: Manages live emergency requests posted by hospitals, trauma wards, or patient families.")\n',
        '    add_p("• 4. Relation PLEDGES (Commitment & Coordination Tracking):")\n',
        '    add_p("   - Primary Key: id (UUID, Auto-generated default)\\n" \\\n',
        '          "   - Foreign Keys: request_id REFERENCES blood_requests(id) ON DELETE CASCADE, donor_id REFERENCES donors(id) ON DELETE SET NULL\\n" \\\n',
        '          "   - Attributes: donor_name VARCHAR(120), donor_phone VARCHAR(20), donor_blood_group VARCHAR(5), pledge_status VARCHAR(20) CHECK, note TEXT, created_at TIMESTAMP WITH TIME ZONE\\n" \\\n',
        '          "   - Purpose: Coordinates donor commitments to specific patient requests, preventing duplicate responses.")\n',
        '    tbl_sch = doc.add_table(rows=5, cols=5)\n',
        '    tbl_sch.alignment = WD_TABLE_ALIGNMENT.CENTER\n',
        '    tbl_sch.autofit = False\n',
        '    sch_headers = ["Entity Name", "Primary Key", "Foreign Keys", "Key Constraints & Indexes", "Primary System Responsibility"]\n',
        '    widths_sch = [Inches(1.2), Inches(1.1), Inches(1.4), Inches(1.8), Inches(1.8)]\n',
        '    for i, h in enumerate(sch_headers):\n',
        '        cell = tbl_sch.cell(0, i)\n',
        '        cell.width = widths_sch[i]\n',
        '        set_cell_background(cell, "1B2A72")\n',
        '        set_cell_margins(cell, top=60, bottom=60, left=50, right=50)\n',
        '        p = cell.paragraphs[0]\n',
        '        p.alignment = WD_ALIGN_PARAGRAPH.CENTER\n',
        '        r = p.add_run(h)\n',
        '        format_run(r, "Calibri", 8.5, bold=True, color_rgb=(0xFF, 0xFF, 0xFF))\n',
        '    sch_rows = [\n',
        '        ("USERS", "id (UUID)", "None", "email (UNIQUE), PBKDF2 Password Digest", "Authentication, credential security, profile management"),\n',
        '        ("DONORS", "id (UUID)", "None", "Indexed: blood_group, city, is_available", "Geospatial discovery, biological compatibility search"),\n',
        '        ("BLOOD_REQUESTS", "id (UUID)", "None", "Indexed: status, city, urgency_level", "Urgent demand tracking, emergency hospital triage"),\n',
        '        ("PLEDGES", "id (UUID)", "request_id (CASCADE), donor_id (SET NULL)", "Status: pledged, confirmed, completed", "Donor-to-patient fulfillment coordination")\n',
        '    ]\n',
        '    for r_idx, r_data in enumerate(sch_rows):\n',
        '        row_cells = tbl_sch.rows[r_idx + 1].cells\n',
        '        bg = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"\n',
        '        for c_idx, val in enumerate(r_data):\n',
        '            cell = row_cells[c_idx]\n',
        '            cell.width = widths_sch[c_idx]\n',
        '            set_cell_background(cell, bg)\n',
        '            set_cell_margins(cell, top=50, bottom=50, left=50, right=50)\n',
        '            p = cell.paragraphs[0]\n',
        '            p.alignment = WD_ALIGN_PARAGRAPH.LEFT\n',
        '            r = p.add_run(val)\n',
        '            is_bold = (c_idx == 0)\n',
        '            c_text = (0x1B, 0x2A, 0x72) if c_idx == 0 else (0x1E, 0x29, 0x3B)\n',
        '            format_run(r, "Calibri", 8.5, bold=is_bold, color_rgb=c_text)\n',
        '    p_s_cap = doc.add_paragraph()\n',
        '    p_s_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER\n',
        '    p_s_cap.paragraph_format.space_before = Pt(4)\n',
        '    p_s_cap.paragraph_format.space_after = Pt(12)\n',
        '    r_sc = p_s_cap.add_run("Table 3.3: Summary of Relational Entities, Keys, and Constraints")\n',
        '    format_run(r_sc, "Calibri", 9, italic=True, color_rgb=(0x64, 0x74, 0x8B))\n',
        '\n'
    ]
    lines = lines[:start_idx] + new_lines + lines[end_idx:]
    with open('build_full_report.py', 'w', encoding='utf-8') as f:
        f.writelines(lines)
    print(f'Successfully patched lines {start_idx} to {end_idx}.')
else:
    print('Indices not found.')

