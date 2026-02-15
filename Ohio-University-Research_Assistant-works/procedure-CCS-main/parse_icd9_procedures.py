import csv
import re
import sys

def parse_icd9_procedures(input_path, output_path):
    """
    Parses the AppendixDMultiPR.txt file to extract ICD-9 Procedure Codes
    and their Multi-Level CCS hierarchy using standard libraries.
    """
    
    rows = []
    
    # State to keep track of current hierarchy
    current_l1 = (None, None)
    current_l2 = (None, None)
    current_l3 = (None, None)
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except UnicodeDecodeError:
        with open(input_path, 'r', encoding='latin-1') as f:
            lines = f.readlines()

    for line in lines:
        stripped_line = line.strip()
        if not stripped_line:
            continue
            
        # Check for Header (Category)
        if not line.startswith(' '):
            parts = stripped_line.split(maxsplit=1)
            if len(parts) < 2:
                continue 
                
            cat_code = parts[0]
            rest = parts[1]
            
            if not re.match(r'^[\d\.]+$', cat_code):
                continue

            # Clean the label
            label = rest
            label = re.sub(r'\s*\[.*?\]', '', label)
            label = re.sub(r'\s+\d[\d\s]*$', '', label)
            label = label.strip()
            
            # Determine Level
            dots = cat_code.count('.')
            level = dots + 1
            
            if level == 1:
                current_l1 = (cat_code, label)
                current_l2 = (None, None)
                current_l3 = (None, None)
            elif level == 2:
                current_l2 = (cat_code, label)
                current_l3 = (None, None)
            elif level == 3:
                current_l3 = (cat_code, label)
            
        else:
            # Codes
            codes = stripped_line.split()
            
            for code in codes:
                # Basic validation to skip page numbers or weird artifacts
                # ICD-9 procedure codes are typically 2-4 digits
                if not re.match(r'^\d+$', code):
                    continue
                    
                row = {
                    'Procedure_Code': code,
                    'L1_Code': current_l1[0],
                    'L1_Label': current_l1[1],
                    'L2_Code': current_l2[0],
                    'L2_Label': current_l2[1],
                    'L3_Code': current_l3[0],
                    'L3_Label': current_l3[1]
                }
                rows.append(row)

    # Write to CSV
    fieldnames = ['Procedure_Code', 'L1_Code', 'L1_Label', 'L2_Code', 'L2_Label', 'L3_Code', 'L3_Label']
    
    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
            
        print(f"Successfully parsed {len(rows)} codes.")
        print(f"Saved to {output_path}")
        
        # Preview
        print("\nSample rows:")
        for i, row in enumerate(rows[:5]):
            print(row)
            
    except Exception as e:
        print(f"Error writing CSV: {e}")

if __name__ == "__main__":
    INPUT_FILE = r"c:\Users\xu413\Desktop\procedure-CCS\AppendixDMultiPR.txt"
    OUTPUT_FILE = r"c:\Users\xu413\Desktop\procedure-CCS\icd9_procedure_hierarchy.csv"
    
    parse_icd9_procedures(INPUT_FILE, OUTPUT_FILE)
