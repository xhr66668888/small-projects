import csv
import re

def parse_appendix_b(filepath):
    """
    Parses AppendixBSinglePR.txt to map ICD-9 codes to CCS codes.
    Returns a list of dicts: [{'ICD9_Code': ..., 'CCS_Code': ..., 'CCS_Label': ...}]
    """
    data = []
    current_ccs_code = None
    current_ccs_label = None
    
    # Header pattern: Starts with a digit, followed by whitespace, then text.
    # Note: We must be careful. "1    Incision..." matches.
    # Code lines start with whitespace: "     0101..."
    
    # Regex to capture header: (Start of string)(Digit+)(Whitespace+)(Remaining Text)
    # We will use manual string inspection for robust "starts with whitespace" check.
    
    header_pattern = re.compile(r'^(\d+)\s+(.+)$')

    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            # We need the raw line to check indentation
            raw_line = line.rstrip() # remove trailing newline
            if not raw_line:
                continue
            
            # Check for Header: Starts with digit (not whitespace)
            # The previous regex `r'^(\d+)\s+(.+)$'` works IF the line doesn't have leading spaces.
            # Let's verify if the file has 0 indentation for headers.
            # Based on previous `view_file`:
            # "1    Incision..." -> Starts with '1'.
            # "     0101..." -> Starts with ' '.
            
            if raw_line[0].isdigit():
                # Potential Header
                match = header_pattern.match(raw_line)
                if match:
                    current_ccs_code = match.group(1)
                    current_ccs_label = match.group(2).strip()
            elif raw_line[0].isspace():
                # Potential Codes
                # MUST have a current category
                if current_ccs_code:
                    codes = raw_line.split()
                    for code in codes:
                        clean_code = code.strip()
                        # Pad to at least 3 digits if it looks like a short number
                        if clean_code.isdigit() and len(clean_code) < 3:
                            clean_code = clean_code.zfill(3)
                        
                        data.append({
                            'ICD9_Code': clean_code,
                            'CCS_Code': current_ccs_code,
                            'CCS_Label': current_ccs_label
                        })
    return data

def parse_appendix_d(filepath):
    """
    Parses AppendixDMultiPR.txt to get hierarchy.
    Returns a dictionary keyed by CCS_Code: 
    {CCS_Code: {'L1_Code': ..., 'L1_Label': ..., 'L2_Code': ..., 'L2_Label': ...}}
    """
    hierarchy_map = {}
    
    curr_l1_code = None
    curr_l1_label = None
    curr_l2_code = None
    curr_l2_label = None
    
    # L1 Pattern: Start with Digit, Space, Text. (No dots in digit part)
    # e.g. "1         Operations..."
    l1_patterns = re.compile(r'^(\d+)\s+(.+?)(?:\s+\d[\d\s]*$|$)') 
    
    # Sub-level Pattern: Digit.Digit[.Digit...]
    # Capture the full numbering string (e.g. 1.1 or 1.1.1)
    # Note: Use greedy match for the numbering
    sub_pattern = re.compile(r'^(\d+(?:\.\d+)+)\s+(.+)$')
    
    # CCS Extractor: [X.]
    ccs_extract_pattern = re.compile(r'\[(\d+)\.\]')

    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            
            # Check L1
            match_l1 = l1_patterns.match(line)
            if match_l1 and '.' not in match_l1.group(1):
                curr_l1_code = match_l1.group(1)
                curr_l1_label = match_l1.group(2).strip()
                # Reset L2 when new L1 starts
                curr_l2_code = None
                curr_l2_label = None
                continue
            
            # Check Sub-levels (L2 or L3)
            match_sub = sub_pattern.match(stripped)
            if match_sub:
                full_code_str = match_sub.group(1) # e.g. "1.1" or "9.10.1"
                label_part = match_sub.group(2)
                
                # Check for CCS Tag [X.]
                ccs_match = ccs_extract_pattern.search(label_part)
                ccs_val = ccs_match.group(1) if ccs_match else None
                
                # Clean Label
                clean_label = label_part
                if ccs_val:
                    clean_label = label_part.replace(ccs_match.group(0), '').strip()
                
                dots = full_code_str.count('.')
                
                if dots == 1: # Level 2 (e.g. 1.1)
                    # This IS a Level 2 Header.
                    curr_l2_code = full_code_str
                    curr_l2_label = clean_label
                    
                    if ccs_val:
                        # CCS is defined at Level 2.
                        # So L2 Parent is ITSELF.
                        # User wants L2_Code/Label populated.
                        hierarchy_map[ccs_val] = {
                            'L1_Code': curr_l1_code,
                            'L1_Label': curr_l1_label,
                            'L2_Code': curr_l2_code,
                            'L2_Label': curr_l2_label
                        }
                        
                elif dots >= 2: # Level 3 (e.g. 9.10.1)
                    # This is a sub-node. 
                    # If it has a CCS tag, link it to the current L2.
                    if ccs_val:
                        # Parent L2 must be active
                        hierarchy_map[ccs_val] = {
                            'L1_Code': curr_l1_code,
                            'L1_Label': curr_l1_label,
                            'L2_Code': curr_l2_code, # Parent L2
                            'L2_Label': curr_l2_label
                        }
                    else:
                        # Just a detail node with no CCS? Ignore or track?
                        # Usually CCS codes are the leaves we care about.
                        pass
    
    return hierarchy_map

def main():
    print("Parsing Appendix B...")
    codes_data = parse_appendix_b('AppendixBSinglePR.txt')
    print(f"Found {len(codes_data)} ICD-9 code mappings.")
    
    print("Parsing Appendix D...")
    hierarchy_map = parse_appendix_d('AppendixDMultiPR.txt')
    print(f"Found {len(hierarchy_map)} CCS category hierarchy entries.")
    
    # Merge
    print("Merging...")
    final_rows = []
    
    # [Procedure_Code, Procedure_Description, L3_Code, L3_Label, L2_Code, L2_Label, L1_Code, L1_Label]
    header = ['Procedure_Code', 'Procedure_Description', 'L3_Code', 'L3_Label', 'L2_Code', 'L2_Label', 'L1_Code', 'L1_Label']
    
    for item in codes_data:
        ccs = item['CCS_Code']
        h_info = hierarchy_map.get(ccs, {})
        
        row = {
            'Procedure_Code': item['ICD9_Code'],
            'Procedure_Description': '',
            'L3_Code': item['CCS_Code'],
            'L3_Label': item['CCS_Label'],
            'L2_Code': h_info.get('L2_Code', ''),
            'L2_Label': h_info.get('L2_Label', ''),
            'L1_Code': h_info.get('L1_Code', ''),
            'L1_Label': h_info.get('L1_Label', '')
        }
        final_rows.append(row)
        
    output_file = 'icd9_procedure_hierarchy.csv'
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(final_rows)
        
    print(f"Saved to {output_file}")
    
    # Proof/Verify
    print("\nSample rows with leading zeros in Procedure_Code:")
    count = 0
    for row in final_rows:
        if row['Procedure_Code'].startswith('0'):
            print(f"{row['Procedure_Code']}, {row['L3_Code']}, {row['L3_Label']}")
            count += 1
            if count >= 5:
                break

if __name__ == "__main__":
    main()
