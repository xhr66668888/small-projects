try:
    with open('qa_report.txt', 'r', encoding='utf-16') as f:
        print(f.read())
except Exception as e:
    print(f"UTF-16 failed: {e}")
    try:
        with open('qa_report.txt', 'r', encoding='utf-8') as f:
            print(f.read())
    except Exception as e2:
        print(f"UTF-8 failed: {e2}")
        with open('qa_report.txt', 'r', encoding='latin-1') as f3:
            print(f3.read())
