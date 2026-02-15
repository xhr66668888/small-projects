import pandas as pd
import requests
import os
import re

# --- Configuration ---
# Paths are relative to the project root
ICD9_INPUT = os.path.join("backup", "icd9_PERFECT_BACKUP.csv")
ICD10_INPUT = os.path.join("data", "icd10_ccs_combined_source.csv")
ICD10_DICT_FILE = "icd10pcs_order_2026.txt"
OUTPUT_DIR = "output"

# --- PART 1: ICD-10 Logic (Parse Order File) ---
def get_icd10_l4_map():
    l4_map = {}
    if not os.path.exists(ICD10_DICT_FILE):
        print(f"Warning: {ICD10_DICT_FILE} not found.")
        return l4_map
    
    print(f"Parsing ICD-10 Dictionary: {ICD10_DICT_FILE}...")
    with open(ICD10_DICT_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            # File format: Index (5 chars) | Code (7 chars) | Valid (1 char) | Description
            parts = line.split()
            if len(parts) >= 4:
                code_candidate = parts[1]
                # We only want 3-character Root Operations (e.g., 008, 0YB)
                if len(code_candidate) == 3:
                    # Extract description (everything after the valid flag)
                    desc = " ".join(parts[3:])
                    l4_map[code_candidate] = desc
    return l4_map

# --- PART 2: ICD-9 Logic (Dot Injection Strategy) ---
def fetch_icd9_rich_dict():
    # This source contains "39.2 Other shunt..." format
    url = "https://raw.githubusercontent.com/kshedden/icd9/master/icd9/resources/icd9.txt"
    print(f"Downloading Rich ICD-9 Dictionary from {url}...")
    mapping = {}
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            for line in r.text.splitlines():
                # Format: "39.2 Other shunt..."
                parts = line.split(maxsplit=1)
                if len(parts) == 2:
                    code, desc = parts
                    mapping[code.strip()] = desc.strip()
    except Exception as e:
        print(f"Error downloading ICD-9 dict: {e}")
    return mapping

def get_icd9_l4_label(code, mapping):
    # L4 Code is the first 3 digits of the procedure code
    l4_code = str(code)[:3]
    
    # Strategy 1: Exact Match (e.g., 999 -> 999)
    if l4_code in mapping:
        return mapping[l4_code]
        
    # Strategy 2: Dot Injection (Professor's Requirement)
    # Convert 392 -> 39.2
    if len(l4_code) == 3:
        dotted = l4_code[:2] + "." + l4_code[2:]
        if dotted in mapping:
            return mapping[dotted]
            
    # Fallback
    return "Category " + l4_code

# --- Main Pipeline ---
def main():
    if not os.path.exists(OUTPUT_DIR): os.makedirs(OUTPUT_DIR)
    
    # ---------------- Process ICD-10 ----------------
    print("\n>>> Processing ICD-10...")
    icd10_l4_map = get_icd10_l4_map()
    
    if os.path.exists(ICD10_INPUT):
        df_10 = pd.read_csv(ICD10_INPUT, dtype=str)
        # Clean quotes
        df_10.columns = [c.replace("'", "") for c in df_10.columns]
        for col in df_10.columns: df_10[col] = df_10[col].str.replace("'", "")
        
        # Rename to Standard
        rename_map = {
            'ICD-10-PCS CODE': 'Procedure_Code', 'ICD-10-PCS CODE DESCRIPTION': 'Procedure_Description',
            'CCS CATEGORY': 'L3_Code', 'CCS CATEGORY DESCRIPTION': 'L3_Label',
            'MULTI CCS LVL 2': 'L2_Code', 'MULTI CCS LVL 2 LABEL': 'L2_Label',
            'MULTI CCS LVL 1': 'L1_Code', 'MULTI CCS LVL 1 LABEL': 'L1_Label'
        }
        df_10 = df_10.rename(columns=rename_map)
        
        # Filter Orphans
        df_10 = df_10.dropna(subset=['L1_Code', 'L2_Code'])
        
        # Add L4
        df_10['L4_Code'] = df_10['Procedure_Code'].apply(lambda x: str(x)[:3])
        df_10['L4_Label'] = df_10['L4_Code'].map(icd10_l4_map)
        df_10['L4_Label'] = df_10['L4_Label'].fillna("ICD-10 Root Operation " + df_10['L4_Code'])
        
        # Save
        cols = ['Procedure_Code', 'Procedure_Description', 'L4_Code', 'L4_Label', 'L3_Code', 'L3_Label', 'L2_Code', 'L2_Label', 'L1_Code', 'L1_Label']
        df_10[cols].to_csv(os.path.join(OUTPUT_DIR, "icd10_procedure_hierarchy_5level_revised.csv"), index=False)
        print("Saved ICD-10 Revised.")

    # ---------------- Process ICD-9 ----------------
    print("\n>>> Processing ICD-9...")
    if os.path.exists(ICD9_INPUT):
        df_9 = pd.read_csv(ICD9_INPUT, dtype=str)
        rich_dict = fetch_icd9_rich_dict()
        
        # Add L4 Code
        df_9['L4_Code'] = df_9['Procedure_Code'].apply(lambda x: str(x)[:3])
        
        # Add L4 Label (Using Dot Injection)
        df_9['L4_Label'] = df_9['Procedure_Code'].apply(lambda x: get_icd9_l4_label(x, rich_dict))
        
        # Reorder and Save
        final_cols = ['Procedure_Code', 'Procedure_Description', 'L4_Code', 'L4_Label', 'L3_Code', 'L3_Label', 'L2_Code', 'L2_Label', 'L1_Code', 'L1_Label']
        # Ensure we don't duplicate columns if L4 already existed in backup
        out_df = df_9[[c for c in df_9.columns if c not in ['L4_Code', 'L4_Label']]]
        out_df['L4_Code'] = df_9['L4_Code']
        out_df['L4_Label'] = df_9['L4_Label']
        out_df = out_df[final_cols]
        
        out_df.to_csv(os.path.join(OUTPUT_DIR, "icd9_procedure_hierarchy_5level_revised.csv"), index=False)
        print("Saved ICD-9 Revised.")
    else:
        print(f"Error: {ICD9_INPUT} not found.")

if __name__ == "__main__":
    main()