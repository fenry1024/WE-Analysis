# Get list of topics 
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient, ASCENDING
from datetime import datetime
import re
import config as path

# MongoDB 
client = MongoClient(path.mongo_path)
db = client[path.database]

collection = db["icwe_all_data"]
collection.create_index([("year", ASCENDING)], unique=True)

topics_collection = db["list_topics"]
topics_collection.create_index([("year", ASCENDING)], unique=True)  

#current_year = 2024 # datetime.now().year
years = list(range(path.current_year, path.current_year - 10, -1))

categories = {
    "call for papers": ["call", "track","topic"],
    "program": ["program"],
    "workshop": ["workshop"]
}

# 3.1 First Logic for extracting list of topics
def get_page_content(url, category, depth=1, max_depth=3, visited_urls=None):
    if visited_urls is None:
        visited_urls = set()
    try:
        response = requests.get(url)
        response.raise_for_status()
        response.encoding = 'utf-8'
    except requests.exceptions.RequestException as e:
        print(f"Failed to access {url}: {e}")
        return ""

    page_soup = BeautifulSoup(response.text, "html.parser")

    if category == "call for papers":
        return extract_topics_list(page_soup, base_url=url, depth=depth, max_depth=max_depth, visited_urls=visited_urls)
    elif category == "program":
        return extract_program_table(page_soup)
    elif category == "workshop":
        return extract_workshop_content(page_soup)
    return ""

# 3.1.1 Extract and process List of topics from CFPs
def extract_topics_list(soup, base_url=None, depth=1, max_depth=2, visited_urls=None):
    if visited_urls is None:
        visited_urls = set()  

    content = []
    entry_content_divs = soup.find_all("div", class_=re.compile(r"(entry-content|row|container|field|field-item even)", re.IGNORECASE))
    seen_entries = set()

    for div in entry_content_divs:
        for ul in div.find_all("ul"):
            li_items = []
            for li in ul.find_all("li"):
                text = li.get_text().strip()
                if not text:  
                    continue
                
                link = li.find("a")
                href = link.get("href", "").strip() if link else None

                if href:
                    full_url = urljoin(base_url, href.split("#")[0]) if base_url else href.split("#")[0]
                    
                    if full_url not in visited_urls and depth < max_depth:  
                        visited_urls.add(full_url)  
                        nested_content = fetch_and_extract(full_url, base_url, depth + 1, max_depth, visited_urls)
                       
                        if nested_content:  
                            li_items.append(f"{text})")
                            li_items.extend([" |" + line for line in nested_content.split("\n")])
                        else:  
                            li_items.append(text)
                        
                else:
                    li_items.append(text)  
            # Process data
            has_number = any(re.search(r'\d', li) for li in li_items)
            has_university = any("university" in li.lower() for li in li_items)
            single_item_list = len(li_items) == 1

            if has_number or not li_items or has_university or single_item_list:
                continue

            header_text = ""
            prev_tag = ul.find_previous(["p", "h4", "h3","h2"])
            while prev_tag and not header_text.strip():
                header_text = prev_tag.get_text().strip()
                prev_tag = prev_tag.find_previous(["p", "h"])

            # Only the initial non-recursive list is filtered to include “topic”/“area”/“web” and exclude “workshop”/“closed”/“session”/“chairs”.
            if depth==1:
                if header_text and (
                    any(keyword in header_text.lower() for keyword in ["topic", "area", "web"]) and
                    not any(exclude in header_text.lower() for exclude in ["workshop", "closed", "session", "chairs","talk"])
                ):
                    entry_tuple = (header_text, tuple(li_items))
                    if entry_tuple not in seen_entries:
                        content.append(f"Header: {header_text}")
                        content.extend([f"-{item}" for item in li_items])
                        seen_entries.add(entry_tuple)
            else:
                entry_tuple = (header_text, tuple(li_items))
                if entry_tuple not in seen_entries and header_text:
                    content.append(f"Header: {header_text}")
                    content.extend([f"-{item}" for item in li_items])
                    seen_entries.add(entry_tuple)

    return "\n".join(content) if content else "No topics list found."
def fetch_and_extract(url, base_url=None, depth=1, max_depth=2, visited_urls=None):

    try:
        response = requests.get(url)
        response.raise_for_status()
        response.encoding = 'utf-8'
    except requests.exceptions.RequestException as e:
        print(f"Failed to access {url}: {e}")
        return ""

    soup = BeautifulSoup(response.text, "html.parser")
    return extract_topics_list(soup, base_url=base_url, depth=depth, max_depth=max_depth, visited_urls=visited_urls)

# 3.1.2 Extract and process List of topics from Program
def extract_program_table(soup):
    tables = soup.find_all("table")
    extracted_cells = []

    def match_condition_1(text):
        return ((any(word1 in text for word1 in ["Session", "Internet of things"]) or re.search(r'\bS\d+\b', text)) and
                not any(keyword in text for keyword in ["Workshop", "Tutorial", "Closing", "Opening", "Keynote", "Demo","PhD", "Symposium"]) and
                not re.search(r'\b(T\d+|A\d+)\b', text) and
                '"' not in text)

    def match_condition_2(text):
        return (any(word in text for word in ["Web", "Data", "Track"]) and
                "chair" in text.lower() and
                not any(keyword in text for keyword in ["Workshop", "Tutorial", "Closing", "Opening", "Keynote", "Demo", "PhD", "Symposium"]) and
                not re.search(r'\b(T\d+|A\d+)\b', text) and
                '"' not in text)

    def match_condition_3(text):
        return ("Web" in text and
                not any(keyword in text for keyword in ["Workshop", "Tutorial", "Closing", "Opening", "Keynote", "Demo","PhD", "Symposium"]) and
                not re.search(r'\b(T\d+|A\d+)\b', text) and
                '"' not in text)

    def filter_text(text):
        if re.search(r'[()]|January|February|March|April|May|June|July|August|September|October|November|December|\bA\d\b|Auditorium', text):
            cutoff = re.search(r'[()]|January|February|March|April|May|June|July|August|September|October|November|December|\bA\d\b|Auditorium', text)
            text = text[:cutoff.start()].strip()
            if "Room" in text:
                room_index = text.index("Room")
                if room_index > 20:
                    text = text[:room_index].strip()
                else:
                    text = text[room_index + len("Room"):].strip()
        elif "Room" in text:
            room_index = text.index("Room")
            if room_index > 20:
                text = text[:room_index].strip()
            else:
                text = text[room_index + len("Room"):].strip()
        elif "-" in text:
            dash_index = text.index("-")
            text = text[:dash_index].strip()

        if re.search(r'chair', text, re.IGNORECASE):
            chair_index = re.search(r'chair', text, re.IGNORECASE).start()
            text = text[:chair_index].strip()
        filtered_text = re.sub(r'^Research\s+Session\b|^I\s+&\s*II\s*|–\s*$','', text).strip()
        filtered_text = re.sub(r'\s+', ' ', filtered_text).strip()
        filtered_text = re.sub(r'[\n\r]+', ' ', filtered_text).strip()
        filtered_text = re.sub(r'\s*(1|2|II|III)$', '', filtered_text)
        filtered_text = re.sub(r'(?<=[a-z\s])I$', '', filtered_text)
        filtered_text = re.sub(r'\[session$', '', filtered_text)
        filtered_text = re.sub(r'^\d+:\s*', '', filtered_text).strip()
        filtered_text = re.sub(r'^S\d+\s*[–\-—]\s*', '', filtered_text).strip()
        # Capitalize words
        excluded_words = {"for", "and", "the", "in", "based", "on", "via"}
        filtered_text = ' '.join(
            word[0].upper() + word[1:] if word.lower() not in excluded_words else word.lower()
            for word in filtered_text.split()
        )
        return filtered_text
    # First Methode
    if tables:
        # Extract cells with conditions
        for table in tables:
            for row in table.find_all("tr"):
                for cell in row.find_all(["td", "th"]):
                    text = cell.get_text(strip=True)
                    if match_condition_1(text):
                        extracted_cells.append(f"- {text}")
        
        if len(extracted_cells) < 2:
            extracted_cells = []
            for table in tables:
                for row in table.find_all("tr"):
                    for cell in row.find_all(["td", "th"]):
                        text = cell.get_text(strip=True)
                        if match_condition_2(text):
                            extracted_cells.append(f"- {text}")

        if len(extracted_cells) < 2:
            extracted_cells = []
            for table in tables:
                for row in table.find_all("tr"):
                    for cell in row.find_all(["td", "th"]):
                        text = cell.get_text(strip=True)
                        if match_condition_3(text):
                            extracted_cells.append(f"- {text}")

        if len(extracted_cells) < 2:
            extracted_cells = []
            for table in tables:
                for div in table.find_all("div", class_="row-eq-height"):
                    for strong in div.find_all("strong"):
                        text = strong.get_text(strip=True)
                        if  len(text) > 6 and not any(keyword in text for keyword in ["2018", "Lectures", "Demo", "Mike", "Practical", "Antti", "How to"]):
                            extracted_cells.append(f"- {text}")    
    # Second Methode
    if not tables or len(extracted_cells) < 2:
        # 2nd method if no table is found
        extracted_cells = []
        events = soup.find_all("a", class_="event event-research")
        for event in events:
            title = event.find("div", class_=lambda cls: cls and "event-title" in cls)
            if title:
                title_text=title.get_text(strip=True)
                excluded_words = {"for", "and", "the", "in", "based", "on", "via"}
                filter_title = ' '.join(
                    word[0].upper() + word[1:] if word.lower() not in excluded_words else word.lower()
                    for word in title_text.split()
                )
                extracted_cells.append(filter_title)
        
        return extracted_cells if extracted_cells else ["No program table found."]
    # Filtering extracted text
    filtered_cells = [filter_text(cell[2:]).strip() for cell in extracted_cells]
    filtered_cells = list(dict.fromkeys(filtered_cells))
    return filtered_cells if filtered_cells else ["No program table found."]

# 3.1.3 Extract List of topics from Workshop 
def extract_workshop_content(soup):
    # Extract table first
    table_content = extract_program_table(soup)
    if "No program table found." not in table_content:
        return table_content
    
    text_content = []
    target_divs = soup.find_all("div", class_=re.compile(r"content", re.IGNORECASE)) + \
                  soup.find_all("div", id="workshop")

    for div in target_divs:
        for tag in div.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "li"]):
            
            if tag.name == "ul":
                list_items = [f"- {li.get_text().strip()}" for li in tag.find_all("li") if li.get_text().strip()]
                text_content.extend(list_items)
            else:
                text_content.append(tag.get_text().strip())
    
    return "\n".join(text_content) if text_content else "No workshop content found."

# 2 Extract links from the navigation bar
def extract_navigation_links(soup, url, keywords, max_text_length=20):
    navigation_links = []
    nav_menu = soup.find('ul', class_=re.compile(r"(menu|nav)", re.IGNORECASE))
    
    # Set to keep track of seen URLs for deduplication
    seen_urls = set()

    if not nav_menu:
        print("No navigation menu found.")
        return navigation_links

    for nav_item in nav_menu.find_all("a"):
        nav_text = nav_item.get_text().lower().strip()
        nav_href = nav_item.get("href")

        # Check if the link text contains any of the keywords
        if any(keyword in nav_text for keyword in keywords) and len(nav_text) <= max_text_length:
            full_link = urljoin(url, nav_href) if nav_href else None

            # Only add link if it hasn't been added before
            if full_link and full_link not in seen_urls:
                navigation_links.append((nav_text, full_link))
                seen_urls.add(full_link)  
    return navigation_links

# 4 Extract and process the topic list from the original content.
def extract_topics_from_content(content):
    topics = set()  
    
    if isinstance(content, str):
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            
            if len(line) >= 2:
                for i, char in enumerate(line):
                    if char.isalpha():
                        if i > 0 and line[i-1] == '-':
                            topic = line[i:].strip()
                            if topic and len(topic) > 2:
                                topic = re.sub(r'\s+', ' ', topic).strip()
                                topic = re.sub(r'[\n\r]+', ' ', topic).strip()
                                # Capitalize words
                                excluded_words = {"for", "and", "the", "in", "based", "on", "via"}
                                topic = ' '.join(
                                    word[0].upper() + word[1:] if word.lower() not in excluded_words else word.lower()
                                    for word in topic.split()
                                )
                                topics.add(topic)
                        break  
    
    return list(topics)  

# 3.2 Second logic, if no found list using first logic. 
def extract_topics_from_p_tags(url, base_url=None, depth=1, max_depth=2, visited_urls=None):
    if visited_urls is None:
        visited_urls = set()
        
    try:
        response = requests.get(url)
        response.raise_for_status()
        response.encoding = 'utf-8'
        soup = BeautifulSoup(response.text, "html.parser")
    except requests.exceptions.RequestException as e:
        print(f"Failed to access {url}: {e}")
        return ""

    content = []
    content_divs = soup.find_all("div", class_=re.compile(r"content", re.IGNORECASE))
    
    for div in content_divs:
        for p in div.find_all("p"):
            a_tags = p.find_all("a")
            
            if a_tags:  
                for a in a_tags:
                    href = a.get("href")
                    if href:  
                        full_url = urljoin(url, href.split("#")[0])
                        
                        if full_url not in visited_urls and depth < max_depth:
                            visited_urls.add(full_url)
                            
                            try:
                                new_response = requests.get(full_url)
                                new_response.raise_for_status()
                                new_soup = BeautifulSoup(new_response.text, "html.parser")
                                
                                new_content = extract_topics_list(new_soup, base_url=full_url, depth=depth+1, max_depth=max_depth, visited_urls=visited_urls)
                                if new_content and new_content != "No topics list found.":
                                    content.append(new_content)
                            except requests.exceptions.RequestException as e:
                                print(f"Failed to access {full_url}: {e}")
                    else:  
                        text = a.get_text().strip()
                        if text:  
                            content.append(f"Header: Link Text\n-{text}")
            
    return "\n".join(content) if content else "No content found."

# 1 Main Function
def scrape_icwe_data():
    base_url = "https://icwe{year}.webengineering.org"

    for year in years:
        url = base_url.format(year=year)
        print(f"Processing year: {year} - URL: {url}", flush=True)

        if collection.find_one({"year": year}):
            print(f"Data for year {year} already exists in the database. Skipping.", flush=True)
            continue

        try:
            response = requests.get(url)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"Error accessing {url}: {e}. Skipping this year.")
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        data_entries = []
        all_topics = []  

        for category, keywords in categories.items():
            visited_urls = set()  
            navigation_links = extract_navigation_links(soup, url, keywords, max_text_length=20)

            if not navigation_links:
                print(f"No navigation links found for category '{category}' in year {year}")
                continue

            category_data = {
                "category": category,
                "url": None,
                "title": []
            }
            if category == "call for papers":
                found_content = False  
                cfp_links = []  
                
                # First Logic
                for nav_text, nav_url in navigation_links:
                    if not category_data["url"]:
                        category_data["url"] = nav_url
                    
                    cfp_links.append((nav_text, nav_url))
                    
                    page_content = get_page_content(nav_url, category, depth=1, max_depth=2, visited_urls=visited_urls)
                    
                    if page_content and page_content != "No topics list found.":
                        found_content = True
                        topics = extract_topics_from_content(page_content)
                        all_topics.extend(topics)
                        
                        category_data["title"].append({
                            "title": nav_text,
                            "url": nav_url,
                            "content": page_content
                        })
                
                # Second Logic
                if not found_content:
                    visited_urls.clear()  
                    for nav_text, nav_url in cfp_links:
                        page_content = extract_topics_from_p_tags(nav_url, base_url=url, depth=1, max_depth=2, visited_urls=visited_urls)
                        if page_content and page_content != "No content found.":
                            topics = extract_topics_from_content(page_content)
                            all_topics.extend(topics)
                            category_data["title"].append({
                                "title": nav_text,
                                "url": nav_url,
                                "content": page_content
                            })
            # Add topics from program
            elif category == "program":
                for nav_text, nav_url in navigation_links:
                    if not category_data["url"]:
                        category_data["url"] = nav_url

                    page_content = get_page_content(nav_url, category, depth=2, max_depth=2, visited_urls=visited_urls)
        
                    if page_content and page_content != "No program table found." and len(page_content)>1 : 
                        # Ensure page_content is iterable (list of program items)
                        if isinstance(page_content, list):
                            filtered_items = [item for item in page_content if item != "No valid tables found." and item != "No program table found." ]
                            # Uniqueness of all_topics 
                            for item in filtered_items:
                                cleaned_item = re.sub(r"\s+", "", item).lower()
                                if not any(re.sub(r"\s+", "", existing_item).lower() == cleaned_item for existing_item in all_topics):
                                    all_topics.append(item)
                        else:
                            print(f"Unexpected content format for URL {nav_url}. Skipping.")

                        category_data["title"].append({
                            "title": nav_text,
                            "url": nav_url,
                            "content": page_content
                        })
            else: 
                for nav_text, nav_url in navigation_links:
                    if not category_data["url"]:
                        category_data["url"] = nav_url

                    page_content = get_page_content(nav_url, category, depth=1, max_depth=2, visited_urls=visited_urls)
                    category_data["title"].append({
                        "title": nav_text,
                        "url": nav_url,
                        "content": page_content
                    })

            if category_data["url"] and category_data["title"]:
                data_entries.append(category_data)

        if data_entries:
            try:
                collection.insert_one({"year": year, "data": data_entries})
                
                if all_topics:
                    try:
                        topics_collection.insert_one({
                            "year": year,
                            "topics": list(set(all_topics))  
                        })

                    except Exception as e:
                        print(f"Failed to insert topics for year {year}: {e}")
                
                print(f"Inserted data for year {year}", flush=True)
            except Exception as e:
                print(f"Failed to insert data for year {year}: {e}")
    print("Crawling the list of topics is done!", flush=True)


scrape_icwe_data()
