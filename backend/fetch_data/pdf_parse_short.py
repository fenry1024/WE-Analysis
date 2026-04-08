# Get Content from PDF, Short Text about papers
import os
import re
import fitz  # PyMuPDF
from pymongo import MongoClient
import backend.fetch_data.config as path
from difflib import SequenceMatcher
import requests
import time

# 2  MongoDB 
def init_mongo():
    client = MongoClient(path.mongo_path)  
    db = client[path.database]
    collection = db["papers_short"]
    return collection

# 8 Get Data of citaion 
def get_doi_from_crossref(title):
    crossref_url = "https://api.crossref.org/works"
    params = {"query.title": title, "rows": 1}
    retries = 3  # Number of retries
    for attempt in range(retries):
        try:
            response = requests.get(crossref_url, params=params)
            if response.status_code == 200:
                data = response.json()
                if data['message']['items']:
                    doi = data['message']['items'][0]['DOI']
                    return doi
                else:
                    print("No DOI found for title:", title)
                    return None
            else:
                print(f"Crossref API error: {response.status_code}")
                return None
        except requests.exceptions.RequestException as e:
            print(f"Error occurred: {e}. Retrying ({attempt + 1}/{retries})...")
            time.sleep(5)  # Wait 5 seconds before retrying
    print("Failed to fetch DOI after retries.")
    return None
def get_citation_count_from_opencitations(doi):
    base_url = "https://opencitations.net/index/api/v2/citation-count/doi:"
    url = base_url + doi
    #print(f"Request URL: {url}")  # Debug
    try:
        response = requests.get(url)
        if response.status_code == 200:
            try:
                data = response.json()
                if data and 'count' in data[0]:
                    citation_count = int(data[0]['count'])
                    #print(f"Citation count extracted: {citation_count}")
                    return citation_count
                else:
                    print("No valid count found in response.")
                    return 0
            except Exception as e:
                print(f"JSON parsing error: {e}")
                return 0
        else:
            print(f"Error: Failed to fetch citations, HTTP status code: {response.status_code}")
            return 0
    except Exception as e:
        print(f"Exception occurred while fetching citations: {e}")
        return 0

# 4 Extract title and author information from Contents
def extract_toc(doc):
    toc = []
    #doc = fitz.open(pdf_path)
    found_contents = False  
    other_font = None

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text_blocks = page.get_text("dict")["blocks"]  
        
        current_title = None
        current_authors = []
        title_font = None  

        for block in text_blocks:
            if "lines" not in block:  
                continue
            for i, line in enumerate(block["lines"]):
                if "spans" not in line or not line["spans"]:  
                    continue

                line_text = "".join([span["text"] for span in line["spans"]]).strip()
                line_font = line["spans"][0]["font"] if line["spans"] else None
                # Start of Contents
                if "Contents" in line_text and not found_contents:
                    found_contents = True
                    if i + 1 < len(text_blocks):  
                        next_block = text_blocks[i + 1]
                        if "lines" in next_block and next_block["lines"]:
                            next_first_line = next_block["lines"][0]
                            if "spans" in next_first_line and next_first_line["spans"]:
                                other_font = next_first_line["spans"][0]["font"]    
                    continue
                # End of Contents
                if "Author Index" in line_text:
                    if current_title:
                        toc.append({"title": current_title, "authors": " ".join(current_authors)})
                    return toc

                if found_contents:
                    title_match = re.match(r"^(.*)\.$", line_text)
                    
                    if title_match:
                        buffer_lines = [line_text.split(". . .")[0].strip()]  
                        title_font = line_font 
                        
                        for j in range(i - 1, -1, -1):  
                            prev_line = block["lines"][j]
                            if "spans" not in prev_line or not prev_line["spans"]:
                                continue
                            prev_line_text = "".join([span["text"] for span in prev_line["spans"]]).strip()
                            #prev_line_font = prev_line["spans"][0]["font"] if prev_line["spans"] else None
                            matching_chars_count = sum(
                                len(span["text"]) for span in prev_line["spans"] if span["font"] == title_font
                            )
                            
                            if matching_chars_count > 3:
                                buffer_lines.insert(0, prev_line_text)
                            else:
                                break  

                        if current_title:
                            toc.append({"title": current_title, "authors": " ".join(current_authors)})
                        
                        current_title = " ".join(buffer_lines)
                        current_authors = []  
                    else:
                        if line_font != title_font and line_font != other_font and not line_text.isdigit():
                            current_authors.append(line_text)

        if current_title:
            toc.append({"title": current_title, "authors": " ".join(current_authors)})

    return toc

# 7 Helper function to  extract Abstract, Keywords
def extract_additional_info(doc, start_page,all_page):
    content_abstract = ""
    content_key=""
    end_page= start_page+30
    if end_page>all_page:
        end_page=all_page

    for page_num in range(start_page-2, end_page):  
        page = doc[page_num]
        content_abstract += page.get_text()
    for page_num in range(start_page-2, start_page+3):  
        page = doc[page_num]
        content_key += page.get_text()

    # Search for Abstract, Keywords in the content
    abstract = re.search(r"^Abstract(.*?)(?=\n^Introduction|\n^Keywords|\n^1)", content_abstract, re.S  | re.M)
    keywords = re.search(r"^Keywords(.*?)(?=\nIntroduction|\nReferences|\n1|1|\n\s*Synopsis)", content_key, re.S  | re.M)

    # Safely extract content or return an empty string if not found
    abstract_text = abstract.group(1).strip() if abstract and abstract.group(1) else ""
    keywords_text = keywords.group(1).strip() if keywords and keywords.group(1) else ""

    return {
        "abstract": abstract_text,
        "keywords": keywords_text
    }

# 6 extract Abstract, Keywords
def extract_sections(doc, page_num,all_page):
    additional_info = extract_additional_info(doc, page_num, all_page)
    return additional_info["abstract"], additional_info["keywords"]

# 5 Identify papers in main text
def extract_paper_details(doc, toc,all_page):
    papers = []
    titles_found = set()  
    title_locations = {}  
    start_search = False  
    current_page = 0  

    def normalize_text(text):
        return re.sub(r"\s+", "", text).lower()
    def is_similar1(text1, text2, threshold=0.7):
        similarity = SequenceMatcher(None, text1, text2).ratio()
        return similarity >= threshold
    def is_similar2(text1, text2, threshold=0.60):
        similarity = SequenceMatcher(None, text1, text2).ratio()
        return similarity >= threshold

    # Through each heading in the TOC
    for i, entry in enumerate(toc):
        title = entry["title"]
        authors = entry["authors"]
        title_found = False  

        while current_page < len(doc):
            page = doc[current_page]
            blocks = page.get_text("dict")["blocks"]

            if not start_search:
                for block in blocks:
                    if "Author Index" in "".join([span["text"] for line in block.get("lines", []) for span in line.get("spans", [])]):
                        start_search = True
                        current_page += 1
                        break
                current_page += 1
                continue

            for block in blocks:
                lines = block.get("lines", [])
                for line in lines:
                    spans = line.get("spans", [])
                    for span in spans:
                        text = span["text"].strip()
                        # Matching title of paper to main text
                        if is_similar1(text[:26],title[:26]):
                            title_found = True
                        elif is_similar1(normalize_text(text)[:26],normalize_text(title[:26])):  
                            title_found = True

                        if title_found:
                            titles_found.add(title)
                            title_locations[title] = current_page
                            # get citation
                            doi = get_doi_from_crossref(title)  
                            citation_count = 0
                            if doi:
                                citation_count = get_citation_count_from_opencitations(doi)
                            papers.append({
                                "title": title,
                                "authors": authors,
                                "page": current_page,
                                "citation": citation_count,
                                "doi":"https://doi.org/" + doi,
                            })
                            break
                    if title_found:
                        break
                if title_found:
                    break

            if title_found:
                current_page += 1
                break

            current_page += 1
        # Find the title page by page.
        if not title_found:

            search_start_page = title_locations.get(toc[i-1]["title"], 0)-1 if i > 0 else 0

            for page_num in range(search_start_page, len(doc)):
                page = doc[page_num]
                blocks = page.get_text("dict")["blocks"]

                page_top_text = ""
                for block in blocks:
                    lines = block.get("lines", [])
                    for line in lines:
                        spans = line.get("spans", [])
                        if spans:
                            page_top_text = spans[0]["text"].strip()  
                            break
                    if page_top_text:
                        break

                if is_similar1(page_top_text[:25],title[:25]) or is_similar1(normalize_text(page_top_text[:25]),normalize_text(title[:25])):
                    title_found=True
                    titles_found.add(title)
                    title_locations[title] = page_num
                    doi = get_doi_from_crossref(title)  # Get citation
                    citation_count = 0
                    if doi:
                        citation_count = get_citation_count_from_opencitations(doi)
                    papers.append({
                        "title": title,
                        "authors": authors,
                        "page": page_num,
                        "citation": citation_count,
                        "doi":"https://doi.org/" + doi,
                    })
                    current_page = page_num + 1  
                    break
        if not title_found:

            search_start_page = title_locations.get(toc[i-1]["title"], 0)-1 if i > 0 else 0

            for page_num in range(search_start_page, len(doc)):
                page = doc[page_num]
                blocks = page.get_text("dict")["blocks"]

                page_top_text = ""
                for block in blocks:
                    lines = block.get("lines", [])
                    for line in lines:
                        spans = line.get("spans", [])
                        if spans:
                            page_top_text = spans[0]["text"].strip()  
                            break
                    if page_top_text:
                        break

                if is_similar2(page_top_text[:28],title[:28]) or is_similar2(normalize_text(page_top_text[:30]),normalize_text(title[:30])):
                    title_found=True
                    titles_found.add(title)
                    title_locations[title] = page_num
                    doi = get_doi_from_crossref(title)  # Get citation
                    citation_count = 0
                    if doi:
                        citation_count = get_citation_count_from_opencitations(doi)
                    papers.append({
                        "title": title,
                        "authors": authors,
                        "page": page_num,
                        "citation": citation_count,
                        "doi":"https://doi.org/" + doi,
                    })
                    current_page = page_num + 1  
                    break

        if not title_found: print("Not found title in text: "+title)     
        # Extraction: Abstract, Keywords
        if title_found:
            abstract, keywords= extract_sections(doc, title_locations[title],all_page)
            papers[-1].update({
                "abstract": abstract,
                "keywords": keywords,
            })

    return papers

# 3 Parsing single PDF files (only for paper collecction)
def parse_single_pdf(pdf_path, collection):
    doc = fitz.open(pdf_path)
    full_text = "".join([page.get_text() for page in doc])
    # year
    year = None
    year_match = re.search(r"\b(19|20)\d{2}\b", full_text)
    if year_match:
        year = int(year_match.group(0))
    if year is None: 
        print(f"Warning: Could not extract year")
        return
    # Skip year of existence 
    if collection.find_one({"year": year}):
        print(f"Year {year} already exists in the collection. Skipping.",flush=True)
        return

    toc = extract_toc(doc)
    if not toc:
        print(f"Warning: Could not extract TOC")
        return

    all_page=len(doc)
    papers = extract_paper_details(doc, toc,all_page)

    save_to_mongo(collection, year, papers)

def save_to_mongo(collection, year, papers):
    collection.update_one(
        {"year": year},
        {"$set": {"papers": papers}},
        upsert=True
    )
    print(f"Saved {len(papers)} papers for year {year}.",flush=True)

# 1 Iterate through the folder and parse
def parse_pdfs_in_folder(folder_path):
    collection = init_mongo()
    print("Start parsing pdf files...",flush=True)
    pdf_files = [f for f in os.listdir(folder_path) if f.endswith('.pdf')]
    for pdf_file in pdf_files:
        pdf_path = os.path.join(folder_path, pdf_file)
        print(f"Processing {pdf_path}...", flush=True)
        try:
            parse_single_pdf(pdf_path, collection)
        except Exception as e:
            print(f"Error processing {pdf_path}: {e}",flush=True)
    if collection.find_one({"year": path.current_year}):
        print(f"Parsed pdf file of Year {path.current_year}!",flush=True)
    else: print(f"There is no pdf file of Year {path.current_year}!",flush=True)


