import csv
import random
import re
import sys

def qa_check(csv_path, txt_path):
    print("Starting QA Verification...\n", flush=True)
    
    rows = []
    try:
        with open(csv_path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except FileNotFoundError:
        print(f"Error: CSV file not found at {csv_path}", flush=True)
        return

    # 1. Leading Zero Stress Test
    print("--- 1. Leading Zero Stress Test (Critical) ---", flush=True)
    zero_codes = [r for r in rows if r['Procedure_Code'].startswith('0')]
    if zero_codes:
        sample = random.sample(zero_codes, min(5, len(zero_codes)))
        print(f"Found {len(zero_codes)} codes starting with '0'. Here are 5 random samples:", flush=True)
        for r in sample:
            print(f"  Code: '{r['Procedure_Code']}'", flush=True)
    else:
        print("WARNING: No codes starting with '0' found!", flush=True)
    print(flush=True)

    # 2. Hierarchy & Label Validation
    print("--- 2. Hierarchy & Label Validation ---", flush=True)
    target_code = '0121'
    found = next((r for r in rows if r['Procedure_Code'] == target_code), None)
    if found:
        print(f"Checking Code: {target_code}", flush=True)
        print(f"  L1: {found['L1_Code']} - {found['L1_Label']}", flush=True)
        print(f"  L2: {found['L2_Code']} - {found['L2_Label']}", flush=True)
        print(f"  L3: {found['L3_Code']} - {found['L3_Label']}", flush=True)
        
        # Check for meaningful English
        labels = [found['L1_Label'], found['L2_Label'], found['L3_Label']]
        if all(l and not l.isdigit() for l in labels if l):
            print("  SUCCESS: Labels appear to be meaningful text.", flush=True)
        else:
            print("  WARNING: Some labels might be missing or numeric-only.", flush=True)
    else:
        print(f"WARNING: Code {target_code} not found.", flush=True)
    print(flush=True)

    # 3. Data Shape & Completeness
    print("--- 3. Data Shape & Completeness ---", flush=True)
    num_rows = len(rows)
    num_cols = len(rows[0]) if rows else 0
    print(f"Shape: ({num_rows}, {num_cols})", flush=True)
    
    null_counts = {k: 0 for k in rows[0].keys()} if rows else {}
    for r in rows:
        for k, v in r.items():
            if not v or v.strip() == '':
                null_counts[k] += 1
    
    print("Missing Values per Column:", flush=True)
    for k, v in null_counts.items():
        print(f"  {k}: {v}", flush=True)
    
    if num_rows > 3000:
        print("  SUCCESS: Row count is within expected range (>3000).", flush=True)
    else:
        print("  WARNING: Row count seems low.", flush=True)
    print(flush=True)

    # 4. Comparison with Input
    print("--- 4. Comparison with Input ---", flush=True)
    txt_codes = set()
    try:
        with open(txt_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except UnicodeDecodeError:
         with open(txt_path, 'r', encoding='latin-1') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Error: Text file not found at {txt_path}", flush=True)
        return
                
    for line in lines:
        stripped = line.strip()
        if not stripped: continue
        if line.startswith(' '): # Code line
            codes = stripped.split()
            for c in codes:
                # Basic validation to match parser logic
                if re.match(r'^\d+$', c):
                    txt_codes.add(c)
    
    csv_unique = len(set(r['Procedure_Code'] for r in rows))
    txt_unique = len(txt_codes)
    
    print(f"Unique Codes in CSV: {csv_unique}", flush=True)
    print(f"Unique Codes in Text File: {txt_unique}", flush=True)
    
    if csv_unique == txt_unique:
        print("SUCCESS: Counts match exactly.", flush=True)
    else:
        diff = abs(csv_unique - txt_unique)
        print(f"WARNING: Counts differ by {diff}.", flush=True)

if __name__ == "__main__":
    CSV_PATH = r"c:\Users\xu413\Desktop\procedure-CCS\icd9_procedure_hierarchy.csv"
    TXT_PATH = r"c:\Users\xu413\Desktop\procedure-CCS\AppendixDMultiPR.txt"
    qa_check(CSV_PATH, TXT_PATH)
