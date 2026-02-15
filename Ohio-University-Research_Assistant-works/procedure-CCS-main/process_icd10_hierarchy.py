import csv

# Define file paths
input_file = 'ccs_pr_icd10pcs_2020_1.csv'
output_file = 'icd10_procedure_hierarchy.csv'

# Column mapping (from ICD-10 to ICD-9 format)
column_mapping = {
    "'ICD-10-PCS CODE'": 'Procedure_Code',
    "'CCS CATEGORY'": 'L3_Code',
    "'ICD-10-PCS CODE DESCRIPTION'": 'Procedure_Description',
    "'CCS CATEGORY DESCRIPTION'": 'L3_Label',
    "'MULTI CCS LVL 2'": 'L2_Code',
    "'MULTI CCS LVL 2 LABEL'": 'L2_Label',
    "'MULTI CCS LVL 1'": 'L1_Code',
    "'MULTI CCS LVL 1 LABEL'": 'L1_Label'
}

# Define the correct column order to match ICD-9 format
field_order = ['Procedure_Code', 'Procedure_Description', 'L3_Code', 'L3_Label', 'L2_Code', 'L2_Label', 'L1_Code', 'L1_Label']

# Process the file
with open(input_file, 'r', newline='', encoding='utf-8') as infile, \
     open(output_file, 'w', newline='', encoding='utf-8') as outfile:
    
    # Read the input file
    reader = csv.DictReader(infile)
    
    # Create writer with correct field order
    writer = csv.DictWriter(outfile, fieldnames=field_order)
    writer.writeheader()
    
    # Process rows
    processed_count = 0
    for row in reader:
        # Create new row with mapped column names
        new_row = {}
        for old_key, new_key in column_mapping.items():
            # Remove single quotes from all fields
            new_row[new_key] = row[old_key].strip("'") if row[old_key] else ""
        
        # Filter out rows where L1_Code or L2_Code is empty
        if new_row['L1_Code'] and new_row['L2_Code']:
            # Write row in correct order
            writer.writerow({
                'Procedure_Code': new_row['Procedure_Code'],
                'Procedure_Description': new_row['Procedure_Description'],
                'L3_Code': new_row['L3_Code'],
                'L3_Label': new_row['L3_Label'],
                'L2_Code': new_row['L2_Code'],
                'L2_Label': new_row['L2_Label'],
                'L1_Code': new_row['L1_Code'],
                'L1_Label': new_row['L1_Label']
            })
            processed_count += 1

print(f"Processed {processed_count} rows.")
print("First 3 rows of the output file:")

# Display first 3 rows of output file to verify format
with open(output_file, 'r', newline='', encoding='utf-8') as outfile:
    reader = csv.DictReader(outfile)
    count = 0
    for row in reader:
        if count < 3:
            print(row)
            count += 1
        else:
            break