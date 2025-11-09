import os
import pdfplumber
import docx2txt

def extract_text(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    try:
        if ext == '.pdf':
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    pt = page.extract_text()
                    if pt:
                        text += pt + "\n"
        elif ext == '.docx':
            text = docx2txt.process(file_path) or ""
        elif ext == '.txt':
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
    except Exception:
        return ""
    return text.strip()
def parse_resume(file_path):
    return extract_text(file_path)

