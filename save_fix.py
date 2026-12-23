with open('build_full_report.py', 'r', encoding='utf-8') as f:
    text = f.read()

old_save = """    output_path = "BloodBridge_Academic_Project_Report.docx"
    doc.save(output_path)
    print(f"Report successfully generated and saved to: {output_path}")"""

new_save = """    output_path = "BloodBridge_Project_Report.docx"
    doc.save(output_path)
    print(f"Report successfully generated and saved to: {output_path}")
    try:
        doc.save("BloodBridge_Academic_Project_Report.docx")
        print("Also updated BloodBridge_Academic_Project_Report.docx")
    except PermissionError:
        print("Note: BloodBridge_Academic_Project_Report.docx is currently open in Word. Saved cleanly as BloodBridge_Project_Report.docx.")"""

if old_save in text:
    text = text.replace(old_save, new_save)
    with open('build_full_report.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Updated save handling in build_full_report.py.")
else:
    print("old_save pattern not found directly.")

