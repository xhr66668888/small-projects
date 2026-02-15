# Medical Procedure Hierarchy Dataset

This project generates standardized hierarchical datasets for medical procedures based on ICD-9 and ICD-10 classification systems. The datasets are designed for training hyperbolic embedding models like TrajGPT/SMI.

## Project Structure

```
├── data/
│   ├── icd9_ccs_map.txt          # ICD-9 to CCS mapping (Appendix B)
│   ├── ccs_hierarchy_tree.txt     # CCS hierarchy tree (Appendix D)
│   └── icd10_ccs_source.csv      # ICD-10 PCS data with CCS categories
├── src/
│   └── generate_hierarchy.py     # Main processing script
├── output/                       # Generated datasets (created by script)
├── backup/                       # Validated "Gold Standard" CSVs
├── README.md                     # This documentation
└── clean_root.py                 # Cleanup script
```

## Dataset Versions

### Standard Version
Contains 4 levels of hierarchy:
- **L1**: Top-level categories (e.g., "Operations on the nervous system")
- **L2**: Sub-categories (e.g., "Incision and excision of CNS")
- **L3**: CCS categories (e.g., "1.1")
- **Procedure**: Specific procedure codes (e.g., "0101")

### 5-Level Version
Adds an additional L4 level between CCS categories and specific procedure codes:
- **L1**: Top-level categories
- **L2**: Sub-categories
- **L3**: CCS categories
- **L4**: Intermediate level (first 3 digits of procedure code)
- **Procedure**: Specific procedure codes

For ICD-9, L4 labels are obtained from the CMS32 dictionary.
For ICD-10, L4 labels use a generic "ICD-10 Root Operation XXX" format.

## How to Run

1. Ensure all input files are in the `data/` directory
2. Execute the main processing script:
   ```
   python src/generate_hierarchy.py
   ```
3. Find the generated datasets in the `output/` directory

## Data Cleaning

To clean the root directory of temporary files:
```
python clean_root.py
```
This moves all files except the core project structure to `_trash_bin/`.

## Quality Assurance

All datasets follow these rules:
- Orphan records (missing L1 or L2) are removed
- Column order is consistent across all files
- Descriptions are populated where available
- Consistent naming conventions are used across ICD-9 and ICD-10 datasets