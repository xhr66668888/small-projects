import csv
import sys

def load_cms_dictionary(cms_file):
    """Load CMS dictionary to map 3-digit ICD-9 codes to descriptions"""
    cms_dict = {}
    with open(cms_file, 'r') as f:
        for line in f:
            # Skip empty lines
            if not line.strip():
                continue
            
            # Parse line - format is "code description"
            parts = line.strip().split(' ', 1)
            if len(parts) >= 2:
                code, description = parts[0], parts[1]
                cms_dict[code] = description
    return cms_dict

def process_icd9(input_file, output_file, cms_dict):
    """Process ICD-9 file and add L4 level"""
    with open(input_file, 'r') as infile, open(output_file, 'w', newline='') as outfile:
        reader = csv.DictReader(infile)
        fieldnames = ['Procedure_Code', 'Procedure_Description', 'L4_Code', 'L4_Label'] + [field for field in reader.fieldnames if field != 'Procedure_Code' and field != 'Procedure_Description']
        
        writer = csv.DictWriter(outfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for row in reader:
            proc_code = row['Procedure_Code']
            
            # Create L4_Code (first 3 characters or full code if shorter)
            l4_code = proc_code[:3] if len(proc_code) >= 3 else proc_code
            
            # Create L4_Label from CMS dictionary or generic label
            l4_label = cms_dict.get(l4_code, f"Category {l4_code}")
            
            # Write row with new L4 columns
            new_row = {
                'Procedure_Code': row['Procedure_Code'],
                'Procedure_Description': row['Procedure_Description'],
                'L4_Code': l4_code,
                'L4_Label': l4_label
            }
            
            # Add all other fields
            for field in reader.fieldnames:
                if field not in ['Procedure_Code', 'Procedure_Description']:
                    new_row[field] = row[field]
                    
            writer.writerow(new_row)

def process_icd10(input_file, output_file):
    """Process ICD-10 file and add L4 level"""
    with open(input_file, 'r') as infile, open(output_file, 'w', newline='') as outfile:
        reader = csv.DictReader(infile)
        fieldnames = ['Procedure_Code', 'Procedure_Description', 'L4_Code', 'L4_Label'] + [field for field in reader.fieldnames if field != 'Procedure_Code' and field != 'Procedure_Description']
        
        writer = csv.DictWriter(outfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for row in reader:
            proc_code = row['Procedure_Code']
            
            # Create L4_Code (first 3 characters)
            l4_code = proc_code[:3] if len(proc_code) >= 3 else proc_code
            
            # Create L4_Label (generic for ICD-10)
            l4_label = f"ICD-10 Root Operation {l4_code}"
            
            # Write row with new L4 columns
            new_row = {
                'Procedure_Code': row['Procedure_Code'],
                'Procedure_Description': row['Procedure_Description'],
                'L4_Code': l4_code,
                'L4_Label': l4_label
            }
            
            # Add all other fields
            for field in reader.fieldnames:
                if field not in ['Procedure_Code', 'Procedure_Description']:
                    new_row[field] = row[field]
                    
            writer.writerow(new_row)

def print_first_rows(filename, num_rows=3):
    """Print the first few rows of a CSV file"""
    print(f"\nFirst {num_rows} rows of {filename}:")
    with open(filename, 'r') as f:
        reader = csv.reader(f)
        for i, row in enumerate(reader):
            if i > num_rows:
                break
            print(row)

def main():
    # File paths
    icd9_input = "icd9_procedure_hierarchy_clean_submission.csv"
    icd10_input = "icd10_procedure_hierarchy.csv"
    cms_dict_file = "CMS32_DESC_LONG_SG.txt"
    icd9_output = "icd9_procedure_hierarchy_5level.csv"
    icd10_output = "icd10_procedure_hierarchy_5level.csv"
    
    # Load CMS dictionary
    print("Loading CMS dictionary...")
    cms_dict = load_cms_dictionary(cms_dict_file)
    print(f"Loaded {len(cms_dict)} entries from CMS dictionary")
    
    # Process ICD-9
    print("Processing ICD-9 data...")
    process_icd9(icd9_input, icd9_output, cms_dict)
    print(f"ICD-9 processing complete. Output saved to {icd9_output}")
    
    # Process ICD-10
    print("Processing ICD-10 data...")
    process_icd10(icd10_input, icd10_output)
    print(f"ICD-10 processing complete. Output saved to {icd10_output}")
    
    # Show first 3 rows of each output file
    print_first_rows(icd9_output)
    print_first_rows(icd10_output)

if __name__ == "__main__":
    main()