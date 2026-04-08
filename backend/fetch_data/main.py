# Matching with different Methode, Comparing different models
from backend.fetch_data.crawl_icwe import scrape_icwe_data 
from backend.fetch_data.pdf_parse_short import parse_pdfs_in_folder
#from pdf_parse_full import parse_pdfs_in_folder
import backend.fetch_data.config as set1
from pymongo import MongoClient 
# NLP
from sklearn.feature_extraction.text import TfidfVectorizer 
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer # sBERT
import torch
#from gensim.corpora import Dictionary   # LDA
#from gensim.models import LdaModel
from transformers import AutoTokenizer, AutoModel   # specter
# llm
from transformers import AutoModelForCausalLM, AutoTokenizer
import re

# MongoDB 
def init_mongo():
    try:
        client = MongoClient(set1.mongo_path)  
        db = client[set1.database]
        print("Connected to MongoDB for save data successfully.")
        return db
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        raise

# 2 Get topics and papers from Database
def load_topics_and_papers(db):
    year = set1.current_year
    topics_collection = db["list_topics"]
    if set1.set_text=="full":
        papers_collection = db["papers_full"]
    elif set1.set_text=="short" or set1.set_text=="t" or set1.set_text=="a" or set1.set_text=="ta" or set1.set_text=="ak" or set1.set_text=="tk":
        papers_collection = db["papers_short"]
    papers_doc = papers_collection.find_one({"year": year})
    if papers_doc: 
        papers = papers_doc["papers"] 
    else: raise NoDataFoundError(f"There is no paper collection from {year}")

    topics = []

    if set1.select_topic == "program":
        icwe_data = db["icwe_all_data"]
        icwe_doc = icwe_data.find_one({"year": year})
        if not icwe_doc: 
            raise NoDataFoundError(f"There is no list of topics from {year}")
        else:
            data_items = icwe_doc.get("data", [])
            if len(data_items) > 1 and data_items[1].get("category") == "program":

                topics_list = []
                for title_data in data_items[1].get("title", []):
                    contents = title_data.get("content", [])
                    if len(contents) > 2:
                        topics_list.extend(contents)
                topics = list(set(topics_list))  

        if not topics:
            list_topics_doc = topics_collection.find_one({"year": year})
            if list_topics_doc:
                topics = list_topics_doc.get("topics", [])
            else:
                raise NoDataFoundError(f"There is no list of topics from {year}")

    elif set1.select_topic == "cfp":
        list_topics_doc = topics_collection.find_one({"year": year})
        if not list_topics_doc: 
            raise NoDataFoundError(f"There is no list of topics from {year}")
        else:
            topics = list_topics_doc.get("topics", [])

    return topics, papers

# 3.1 NLP methods (TF-IDF + cosine similarity)
def match_topic_with_nlp(paper, topics):
    # Splicing the contents of a paper into a complete text
    if set1.set_text=="full":
        paper_text = f"Title: {paper['title']}. Abstract:{paper.get('full text', '')}"
    elif set1.set_text=="short":
        paper_text = f"{paper['title']}. Abstract: {paper.get('abstract', '')}. Keywords{paper.get('keywords', '')}"
    elif set1.set_text=="t":
        paper_text = f"Title: {paper['title']}"
    elif set1.set_text=="a":
        paper_text = f"Abstract: {paper.get('abstract', '')}"
    elif set1.set_text=="ta":
        paper_text = f"Title: {paper['title']}. Abstract: {paper.get('abstract', '')}"
    elif set1.set_text=="ak":
        paper_text = f"Abstract: {paper.get('abstract', '')}. Keywords{paper.get('keywords', '')}"
    elif set1.set_text=="tk":
        paper_text = f"Title: {paper['title']}. Keywords{paper.get('keywords', '')}"
    # Text vectorization using TF-IDF
    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform([paper_text] + topics)

    similarity_scores = cosine_similarity(vectors[0:1], vectors[1:]).flatten()

    best_match_index = similarity_scores.argmax()
    return topics[best_match_index]

# 3.2 NLP methods (SBERT + cosine similarity)
def match_topic_with_sbert(paper, topics):
    # Loading the pre-trained Sentence-BERT model
    model = SentenceTransformer('all-MiniLM-L6-v2')  # all-MiniLM-L6-v2  /   paraphrase-MiniLM-L6-v2
    if set1.set_text=="full":
        paper_text = f"Title: {paper['title']}. Abstract:{paper.get('full text', '')}"
    elif set1.set_text=="short":
        paper_text = f"{paper['title']}. Abstract: {paper.get('abstract', '')}. Keywords{paper.get('keywords', '')}"
    elif set1.set_text=="t":
        paper_text = f"Title: {paper['title']}"
    elif set1.set_text=="a":
        paper_text = f"Abstract: {paper.get('abstract', '')}"
    elif set1.set_text=="ta":
        paper_text = f"Title: {paper['title']}. Abstract: {paper.get('abstract', '')}"
    elif set1.set_text=="ak":
        paper_text = f"Abstract: {paper.get('abstract', '')}. Keywords{paper.get('keywords', '')}"
    elif set1.set_text=="tk":
        paper_text = f"Title: {paper['title']}. Keywords{paper.get('keywords', '')}"
    sentences = [paper_text] + topics

    embeddings = model.encode(sentences)
    similarity_scores = cosine_similarity([embeddings[0]], embeddings[1:]).flatten()

    best_match_index = similarity_scores.argmax()
    return topics[best_match_index]

# 3.4 NLP methods (specter2: fine-tuning BERT)
model_name = "allenai/specter2_base"    # allenai/specter
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name)
def encode_document(text):
    # Tokenize the input text
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512) 
    # Get the model's output 
    with torch.no_grad():
        outputs = model(**inputs)
    # Use the mean of the token embeddings (last layer) to get the document embedding
    embeddings = outputs.last_hidden_state.mean(dim=1)
    
    return embeddings
def match_topic_with_specter(paper, year_topics):
    if set1.set_text=="full":
        paper_text = f"Title: {paper['title']}. Abstract: {paper.get('full text', '')}"
    elif set1.set_text=="short":
        paper_text = f"Title: {paper['title']}. Abstract: {paper.get('abstract', '')}. Keywords{paper.get('keywords','')}"
    elif set1.set_text=="t":
        paper_text = f"Title: {paper['title']}"
    elif set1.set_text=="a":
        paper_text = f"Abstract: {paper.get('abstract', '')}"
    elif set1.set_text=="ta":
        paper_text = f"Title: {paper['title']}. Abstract: {paper.get('abstract', '')}"
    elif set1.set_text=="ak":
        paper_text = f"Abstract: {paper.get('abstract', '')}. Keywords{paper.get('keywords', '')}"
    elif set1.set_text=="tk":
        paper_text = f"Title: {paper['title']}. Keywords{paper.get('keywords', '')}"
    # Encode paper text to get paper embedding
    paper_embedding = encode_document(paper_text)
    
    # Encode all year topics to get topic embeddings
    topic_embeddings = []
    for topic in year_topics:
        topic_embedding = encode_document(topic)  
        topic_embeddings.append(topic_embedding)
    
    topic_embeddings = torch.vstack(topic_embeddings)
    similarity_scores = cosine_similarity(paper_embedding.numpy(), topic_embeddings.numpy()).flatten()
    best_topic_index = similarity_scores.argmax()  
    
    return year_topics[best_topic_index]


# 5 Save author information
def extract_and_save_author_info(db, matched_results):
    author_collection = db["author"]

    for result in matched_results:
        year = result["year"]
        topics = result["topics"]

        for topic, papers in topics.items():
            for paper in papers:
                authors_text = paper.get("authors", "")
                title = paper["title"]
                citation = paper.get("citation", 0)
                doi=paper.get("doi","")
                authors = []
                if "," in authors_text and " and " in authors_text:
                    authors = [a.strip() for a in re.split(",| and ", authors_text)]
                elif " and " in authors_text:
                    authors = [a.strip() for a in authors_text.split(" and ")]
                else:
                    authors = [authors_text.strip()]

                for author in authors:
                    if not author:
                        continue
                    existing_author = author_collection.find_one({"author": author})
                    new_paper_entry = {"title": title, "citation": citation, "authors": authors_text,"doi":doi}
                    if existing_author:
                        year_data = existing_author.get("years", {})
                        if str(year) not in year_data:
                            year_data[str(year)] = {"papers": [], "topics": set()}
                        else:
                            year_data[str(year)]["topics"] = set(year_data[str(year)].get("topics", []))    
                        if new_paper_entry not in year_data[str(year)]["papers"]:
                            year_data[str(year)]["papers"].append(new_paper_entry)
                        year_data[str(year)]["topics"].add(topic)
                        year_data[str(year)]["topics"] = list(year_data[str(year)]["topics"])

                        author_collection.update_one(
                            {"author": author},
                            {"$set": {"years": year_data}}
                        )
                    else:
                        year_data = {
                            str(year): {
                                "papers": [new_paper_entry],
                                "topics": [topic],
                            }
                        }
                        author_collection.insert_one(
                            {"author": author, "years": year_data}
                        )

# 1 Main Function
class NoDataFoundError(Exception):
    """Exception raised when no data is found for the specified year."""
    pass
def match_papers_to_topics():
    db = init_mongo()
    print("Generating topics...",flush=True)
    scrape_icwe_data()
    print("Parsing PDF...",flush=True)
    parse_pdfs_in_folder(set1.pdf_path)
    # Step 1: Load data from database
    print("Loading topics and papers from database...", flush=True)
    topics, papers = load_topics_and_papers(db)
    year = set1.current_year
    if not papers:
        raise NoDataFoundError(f"There is no paper collection from {year}")
    if not topics:
        raise NoDataFoundError(f"There is no list of topics from {year}")
    matched_results = []
    year_topic_groups = {}  
    if set1.set_text=="full":
        matched_topics_collection = db["matched_topics_full_"+set1.model]
    elif set1.set_text=="short"  or set1.set_text=="t" or set1.set_text=="a" or set1.set_text=="ta" or set1.set_text=="ak" or set1.set_text=="tk":
        matched_topics_collection = db["matched_topics_"+set1.set_text+"_"+ set1.model]
    # Step 2: Iterate through each year's data and match
    existing_entry = matched_topics_collection.find_one({"year": year})
    if existing_entry:
        print(f"Year {year} already matched. Skipping...")
    else:
        for paper in papers:  
            if set1.model == "TF-IDF+cos":
                topic = match_topic_with_nlp(paper, topics)
            elif set1.model == "SBERT+cos":
                topic = match_topic_with_sbert(paper, topics)
            elif set1.model == "specter":
                topic = match_topic_with_specter(paper, topics)
            if topic not in year_topic_groups:
                year_topic_groups[topic] = []
            year_topic_groups[topic].append({
                "title": paper["title"],
                "authors": paper.get("authors", ""),
                "citation": paper.get("citation", None),
                "doi": paper.get("doi", "")
            })

        print(f"Matched papers for {year}", flush=True)
        matched_results.append({"year": year, "topics": year_topic_groups})
        extract_and_save_author_info(db, matched_results)
        save_matched_results(db, matched_results)
        print("New data is ready!")

# 5 Save to MongoDB
def save_matched_results(db, matched_results):
    if set1.set_text=="full":
        matched_collection = db["matched_topics_full_"+set1.model]
    elif set1.set_text=="short"  or set1.set_text=="t" or set1.set_text=="a" or set1.set_text=="ta" or set1.set_text=="ak" or set1.set_text=="tk":
        matched_collection = db["matched_topics_"+set1.set_text+"_"+ set1.model]
    
    for result in matched_results:
        year_data = {
            "year": result["year"],
            "topics": result["topics"]
        }
        matched_collection.update_one(
            {"year": result["year"]},
            {"$set": year_data},
            upsert=True
        )
        print(f"Saved matches for year {result['year']}.",flush=True)

