# Matching with different Methode, Comparing different models
from crawl_icwe import scrape_icwe_data 
from pdf_parse_short import parse_pdfs_in_folder 
#from pdf_parse_full import parse_pdfs_in_folder
import config as set1
from pymongo import MongoClient 
# NLP
from sklearn.feature_extraction.text import TfidfVectorizer 
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer # sBERT
import torch
from gensim.corpora import Dictionary   # LDA
from gensim.models import LdaModel
from nltk.tokenize import word_tokenize
import nltk_down as words
import nltk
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
    
    topics_collection = db["list_topics"]
    if set1.set_text=="full":
        papers_collection = db["papers_full"]
    elif set1.set_text=="short" or set1.set_text=="t" or set1.set_text=="a" or set1.set_text=="ta" or set1.set_text=="ak" or set1.set_text=="tk":
        papers_collection = db["papers_short"]
    papers = {doc["year"]: doc["papers"] for doc in papers_collection.find()}

    if set1.select_topic=="program":
        icwe_data = db["icwe_all_data"]
        topics = {}
        
        for doc in icwe_data.find():
            year = doc.get("year")
            data_items = doc.get("data", [])
            
            # Process only if there are multiple data entries
            if len(data_items) > 1:
                if data_items[1].get("category") == "program":
                    # Extract topics from the second element's title content
                    topics_list = []
                    for title_data in data_items[1].get("title", []):
                        contents = title_data.get("content", [])
                        if len(contents) > 2:
                            topics_list.extend(contents)
                    if topics_list:
                        topics[year] = list(set(topics_list))  # Remove duplicates
            if year not in topics or not topics[year]:
                list_topics_doc = topics_collection.find_one({"year": year})
                if list_topics_doc:
                    topics[year] = list_topics_doc.get("topics", [])
    elif set1.select_topic=="cfp":
        topics = {doc["year"]: doc["topics"] for doc in topics_collection.find()}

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

# 3.3 NLP methods (LDA: change paremeter to optimize)
def preprocess_text(text):      #lower, punctuation 
    tokens = word_tokenize(text.lower())
    tokens = [t for t in tokens if t.isalpha() and t not in words.stop_words]
    return tokens
def match_topic_with_LDA(paper, year_topics,all_documents):
    
    # Step 1: prepare input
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

    paper_tokens = preprocess_text(paper_text)
      
    if not all_documents:
        if not paper_tokens:
            return year_topics[0]
        dictionary = Dictionary([paper_tokens])  
        corpus = [dictionary.doc2bow(paper_tokens)]
    else:
        dictionary = Dictionary(all_documents)
        corpus = [dictionary.doc2bow(doc) for doc in all_documents]

    # Step 2: Training model
    num_topics = len(year_topics)
    lda_model = LdaModel(corpus=corpus, num_topics=num_topics, id2word=dictionary, passes=10, alpha='auto', eta='auto') # Modify parameters to optimize results

    topics_distribution = lda_model[corpus[0]] 
    if not topics_distribution:
        return year_topics[0]  
    
    # Step 3: Find the topic with the highest probability
    best_topic_index = max(topics_distribution, key=lambda x: x[1])[0]

    return year_topics[best_topic_index]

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

# 3.5 BERTopic
def match_topic_with_bertopic(paper, topics):
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    if set1.set_text == "full":
        paper_text = f"Title: {paper['title']}. Abstract: {paper.get('full text', '')}"
    elif set1.set_text == "short":
        paper_text = f"{paper['title']}. Abstract: {paper.get('abstract', '')}.Keywords{paper.get('keywords', '')}"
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

    paper_embedding = embedding_model.encode([paper_text])[0]
    topic_embeddings = embedding_model.encode(topics)

    similarity_scores = cosine_similarity([paper_embedding], topic_embeddings).flatten()
    best_match_index = similarity_scores.argmax()

    return topics[best_match_index]

# 4.1 LLM methods (llama3.2)
def match_topic_with_llama3_2(paper, year_topics):
    model_name1 = "meta-llama/Llama-3.2-1B"    # meta-llama/Llama-3.2-3B-Instruct  1/3B
    tokenizer1 = AutoTokenizer.from_pretrained(model_name1)
    model1 = AutoModel.from_pretrained(model_name1)
    if set1.set_text == "full":
        paper_text = f"Title: {paper['title']}. Abstract: {paper.get('full text', '')}"
    elif set1.set_text == "short":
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
    
    # Tokenize the paper text
    inputs_paper = tokenizer1(paper_text, return_tensors="pt", truncation=True, max_length=2200)
    with torch.no_grad():
        paper_embedding = model1(**inputs_paper).last_hidden_state.mean(dim=1)  

    topic_embeddings = []
    for topic in year_topics:
        inputs_topic = tokenizer1(topic, return_tensors="pt", truncation=True, max_length=2200)
        with torch.no_grad():
            topic_embedding = model1(**inputs_topic).last_hidden_state.mean(dim=1)  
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
def match_papers_to_topics():
    nltk.download('punkt')       
    nltk.download('punkt_tab')
    db = init_mongo()
    # Step 1: Load data from database
    print("Loading topics and papers from database...", flush=True)
    topics, papers = load_topics_and_papers(db)
    matched_results = []
    # For LDA
    all_documents=[]
    corpus_lda=[]
    for year, year_papers in papers.items():
        if year==2024:
            for paper in year_papers:
                if set1.set_text=="full":
                    paper_text = f"Title: {paper['title']}. Abstract: {paper.get('full text', '')}"
                elif set1.set_text=="short" or set1.set_text=="t" or set1.set_text=="a" or set1.set_text=="ta" or set1.set_text=="ak" or set1.set_text=="tk":
                    paper_text = f"Title: {paper['title']}. Abstract: {paper.get('abstract', '')}. Keywords{paper.get('keywords','')}"
                all_documents =corpus_lda.append(preprocess_text(paper_text))
    
    if set1.set_text=="full":
        matched_topics_collection = db["matched_topics_full_"+set1.model]
    elif set1.set_text=="short"  or set1.set_text=="t" or set1.set_text=="a" or set1.set_text=="ta" or set1.set_text=="ak" or set1.set_text=="tk":
        matched_topics_collection = db["matched_topics_"+set1.set_text+"_"+ set1.model]
    # Step 2: Iterate through each year's data and match
    for year, year_papers in papers.items():
        if year not in topics:
            print(f"Warning: No topics found for year {year}. Skipping...")
            continue           
        
        existing_entry = matched_topics_collection.find_one({"year": year})
        if existing_entry:
            print(f"Year {year} already matched. Skipping...")
            continue
        year_topics = topics[year]
        year_topic_groups = {}

        for paper in year_papers:
            # model: TF-IDF+cos   SBERT+cos...
            if set1.model=="TF-IDF+cos" :     
                topic = match_topic_with_nlp(paper, year_topics)   
            elif set1.model=="SBERT+cos":
                topic= match_topic_with_sbert(paper, year_topics) 
            elif set1.model=="LDA":
                topic= match_topic_with_LDA(paper, year_topics,all_documents)
            elif set1.model=="specter" :
                topic= match_topic_with_specter(paper, year_topics)
            elif set1.model=="BERTopic":
                topic=match_topic_with_bertopic(paper,year_topics)
            elif set1.model=="llama3":
                topic=match_topic_with_llama3_2(paper,year_topics)
                
            if topic not in year_topic_groups:
                year_topic_groups[topic] = []

            year_topic_groups[topic].append({
                "title": paper["title"],
                "authors": paper.get("authors", ""),
                "citation": paper.get("citation", None),
                "doi":paper.get("doi","")
            })

        print("Matched papers for "+ str(year),flush=True)
        matched_results.append({"year": year, "topics": year_topic_groups})
        extract_and_save_author_info(db, matched_results)
    save_matched_results(db, matched_results)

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

if __name__ == "__main__":
    match_papers_to_topics()
    print("All data is ready!")

