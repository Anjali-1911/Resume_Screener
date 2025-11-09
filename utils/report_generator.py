import pandas as pd
from xhtml2pdf import pisa
import os, io

def _ensure_openpyxl():
    try:
        import openpyxl  # noqa: F401
    except Exception:
        raise ImportError("'openpyxl' is required to generate Excel files. Install with: pip install openpyxl")

def generate_excel(resume_name, result, out_path):
    # Ensure dependency is present
    _ensure_openpyxl()

    df = pd.DataFrame({
        'Found Skills': list(result.get('highlights', {}).keys()),
        'Occurrences': list(result.get('highlights', {}).values())
    })
    # Make sure output directory exists
    out_dir = os.path.dirname(out_path)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    # Use explicit engine to avoid ambiguous engine selection
    with pd.ExcelWriter(out_path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Found Skills')

def generate_pdf(resume_name, result, out_path):
    # Format highlights into a list of strings
    highlights = []
    for skill, details in result.get('highlights', {}).items():
        if isinstance(details, dict):
            count = details.get('count', 0)
            highlights.append(f"{skill} (Found {count} times)")
        elif isinstance(details, (int, float)):
            highlights.append(f"{skill} (Found {details} times)")
        else:
            highlights.append(f"{skill} (Found)")
    
    # Get suggestions if available
    suggestions = result.get('suggestions', [])
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
            h1 {{ color: #2563EB; margin-bottom: 20px; }}
            h3 {{ color: #1D4ED8; margin-top: 25px; }}
            .score {{ font-size: 24px; color: #059669; }}
            ul {{ list-style-type: none; padding-left: 0; }}
            li {{ margin: 8px 0; padding: 8px; background: #F3F4F6; border-radius: 4px; }}
            .suggestions {{ margin-top: 30px; }}
            .suggestions li {{ background: #FEF3C7; }}
        </style>
    </head>
    <body>
        <h1>Resume Analysis Report</h1>
        <p><strong>Document:</strong> {resume_name}</p>
        <p class="score">Match Score: {result.get('match_percent')}%</p>
        
        <h3>🎯 Found Skills</h3>
        <ul>
            {''.join(f'<li>{h}</li>' for h in highlights)}
        </ul>
        
        <h3>💡 Skills to Consider</h3>
        <ul>
            {''.join(f'<li>{s}</li>' for s in result.get('missing',[]))}
        </ul>
        
        {'<div class="suggestions"><h3>✨ Suggestions</h3><ul>' + ''.join(f"<li>{s}</li>" for s in suggestions) + '</ul></div>' if suggestions else ''}
    </body>
    </html>
    """
    with open(out_path, 'wb') as f:
        pisa.CreatePDF(html, dest=f)
