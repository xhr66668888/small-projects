import os
import shutil

def clean_root_directory():
    """
    Clean the root directory by moving all files (except specified ones) 
    into a _trash_bin folder
    """
    # Create trash bin if it doesn't exist
    trash_bin = "_trash_bin"
    if not os.path.exists(trash_bin):
        os.makedirs(trash_bin)
    
    # List of files/folders to keep
    keep_items = {
        "data", "src", "output", "backup", "_trash_bin", 
        "README.md", "clean_root.py"
    }
    
    # Get all items in current directory
    all_items = os.listdir(".")
    
    # Move unwanted items to trash bin
    moved_count = 0
    for item in all_items:
        if item not in keep_items:
            try:
                shutil.move(item, os.path.join(trash_bin, item))
                moved_count += 1
                print(f"Moved '{item}' to {trash_bin}/")
            except Exception as e:
                print(f"Error moving '{item}': {e}")
    
    print(f"\nCleanup complete. Moved {moved_count} items to {trash_bin}/")

if __name__ == "__main__":
    clean_root_directory()