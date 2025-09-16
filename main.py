import pdfplumber, io, re, pandas as pd 
from datetime import datetime 
from Connection_sql import get_engine, read_query,read_table


import boto3
import config
bucket = "etl-pdf"
key = "EV_Research_Report.pdf"
obj = s3.get_object(Bucket=bucket, Key = key)
pdf_bytes = obj['Body'].read()



#Extract the full text 
with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
    full_text = "\n".join(page.extract_text() or "" for page in pdf.pages)

# === Step 4: Extract document sections ===
def extract_section(name, text):
    pattern = rf"{name}[\n\r]+(.+?)(?=\n[A-Z][^\n]*[\n\r]|$)"
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else None

#Step 4: Extract Fields

title = full_text.split('\n')[0].strip()

#Author and Date 
author_match = re.search('Author\s*:\s*(.+)',full_text,re.IGNORECASE)
date_match = re.search('DATE\s*:\s*(.+)',full_text,re.IGNORECASE)

author = author_match.group(1).strip() if author_match else None 
doc_date = datetime.strptime(date_match.group(1).strip(),"%B %d, %Y").date() if date_match else None 


summary = extract_section('Project Summary',full_text)

conclusion = extract_section('Conclusion',full_text)

df = pd.DataFrame([{
    "file_name": key.split("/")[-1],
    "file_type": "pdf",
    "title": title,
    "author": author,
    "doc_date": doc_date,
    "project_summary": summary,
    "conclusion": conclusion,
    "full_text": full_text
}])

engine = get_engine("research_analytics")
df.to_sql("extracted_pdf",con = engine, if_exists="replace", index=False)