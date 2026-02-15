import csv

# Count total rows and orphan rows
total_rows = 0
orphan_rows = 0

with open('icd9_procedure_hierarchy_final.csv', 'r', encoding='utf-8') as infile:
    reader = csv.DictReader(infile)
    fieldnames = reader.fieldnames
    
    # Prepare output file
    with open('icd9_procedure_hierarchy_clean_submission.csv', 'w', newline='', encoding='utf-8') as outfile:
        writer = csv.DictWriter(outfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for row in reader:
            total_rows += 1
            
            # Check if L1_Code or L2_Code is missing or empty
            if not row['L1_Code'] or not row['L2_Code'] or row['L1_Code'].strip() == '' or row['L2_Code'].strip() == '':
                orphan_rows += 1
            else:
                # Write valid rows to output file
                writer.writerow(row)

print(f"Original data shape: {total_rows} rows")
print(f"Orphan rows dropped: {orphan_rows}")
print(f"Final row count: {total_rows - orphan_rows}")
print("\nCleaned data saved to 'icd9_procedure_hierarchy_clean_submission.csv'")