import csv

# Load the data and process
input_file = 'icd9_procedure_hierarchy_final.csv'
output_file = 'icd9_procedure_hierarchy_clean_submission.csv'

with open(input_file, 'r', newline='', encoding='utf-8') as infile:
    reader = csv.DictReader(infile)
    rows = list(reader)
    
# Count initial rows
initial_count = len(rows)

# Identify and filter out orphan rows (where L1_Code or L2_Code is empty)
cleaned_rows = []
orphan_count = 0

for row in rows:
    # Check if L1_Code or L2_Code is missing or empty
    if (row['L1_Code'] and row['L1_Code'].strip() != '' and 
        row['L2_Code'] and row['L2_Code'].strip() != ''):
        cleaned_rows.append(row)
    else:
        orphan_count += 1

# Count final rows
final_count = len(cleaned_rows)

# Save cleaned data
with open(output_file, 'w', newline='', encoding='utf-8') as outfile:
    if cleaned_rows:
        writer = csv.DictWriter(outfile, fieldnames=cleaned_rows[0].keys())
        writer.writeheader()
        writer.writerows(cleaned_rows)

# Print report
print(f"Initial row count: {initial_count}")
print(f"Orphan rows removed: {orphan_count}")
print(f"Final row count: {final_count}")