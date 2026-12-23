with open('build_full_report.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Replace Title Page and remove personal certificate/declaration
start_marker = "    p_rep = doc.add_paragraph()"
end_marker = "    # --- ABSTRACT ---"

title_replacement = """    p_rep = doc.add_paragraph()
    p_rep.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_rep.paragraph_format.space_before = Pt(36)
    p_rep.paragraph_format.space_after = Pt(20)
    r_subm = p_rep.add_run("ACADEMIC PROJECT REPORT\\n")
    format_run(r_subm, "Calibri", 13, bold=True, color_rgb=(0x1B, 0x2A, 0x72))
    r_deg = p_rep.add_run("A Comprehensive Technical Dissertation on Decentralized Emergency Healthcare Logistics,\\nReal-Time Immunological Compatibility Matching, and Resilient Cloud-Failover Architecture")
    format_run(r_deg, "Calibri", 11, italic=True, color_rgb=(0x47, 0x55, 0x69))

    p_dom = doc.add_paragraph()
    p_dom.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dom.paragraph_format.space_before = Pt(32)
    p_dom.paragraph_format.space_after = Pt(16)
    r_dom_l = p_dom.add_run("Technical Domain: ")
    format_run(r_dom_l, "Calibri", 11, bold=True, color_rgb=(0x1B, 0x2A, 0x72))
    r_dom_t = p_dom.add_run("Distributed Healthcare Systems & Applied Immunological Informatics\\n")
    format_run(r_dom_t, "Calibri", 11, color_rgb=(0x33, 0x41, 0x55))
    r_stack = p_dom.add_run("System Implementation: Python Flask | Supabase PostgreSQL | SQLite3 | REST API | WGS84 Geolocation")
    format_run(r_stack, "Calibri", 9.5, italic=True, color_rgb=(0x64, 0x74, 0x8B))

    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_date.paragraph_format.space_before = Pt(48)
    r_yr = p_date.add_run("Academic Year: 2026 – 2027\\nDepartment of Computer Science & Engineering")
    format_run(r_yr, "Calibri", 10.5, bold=True, color_rgb=(0x47, 0x55, 0x69))

    doc.add_page_break()

"""

if start_marker in text and end_marker in text:
    part1 = text[:text.find(start_marker)]
    part2 = text[text.find(end_marker):]
    text = part1 + title_replacement + part2
    print("Replaced Title Page and removed personal certificate/declaration.")
else:
    print("Markers not found.")

# 2. In Appendix A, replace author name
text = text.replace(
    'add_p("Authors: Riya Sudhir Sutar, Project Engineering Team, Department of Computer Science & Engineering\\nTarget Conference: IEEE International Conference on Healthcare Informatics (ICHI 2026)")',
    'add_p("Authors: Project Engineering & Research Group, Department of Computer Science & Engineering\\nTarget Conference: IEEE International Conference on Healthcare Informatics (ICHI 2026)")'
)

with open('build_full_report.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Saved updated build_full_report.py.")

