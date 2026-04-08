from fastapi import APIRouter
from backend.database import list_topics_collection, papers_collection,crawl_data_collection
import re
router = APIRouter()

@router.get("/topics")
async def get_topics():
    all_topics = []
    list_topics = list_topics_collection.find()
    for entry in list_topics:
        all_topics.extend(entry.get("topics", []))  
    unique_topics = list(set(all_topics))  
    if not unique_topics:
        return {"error": "No topics found"}
    return {"topics": unique_topics}

@router.get("/{topic}/chart_info")
async def get_topics(topic: str):
    data = list_topics_collection.find({}, {"year": 1, "topics": 1})
    result = []
    
    for entry in data:
        year = entry["year"]
        exists = 1 if topic in entry["topics"] else 0
        topic_source = None 
        if exists:
            crawl_data = crawl_data_collection.find_one({"year": year})
            if crawl_data and "data" in crawl_data:
                found_in_program = False
                found_in_cfp = False
                topic_lower = topic.lower()
                for category_entry in crawl_data["data"]:
                    category = category_entry["category"]
                    if category == "program":
                        for title_entry in category_entry.get("title", []):
                            if topic in title_entry.get("content", []):
                                found_in_program = True
                                break  

                    elif category == "call for papers":
                        for title_entry in category_entry.get("title", []):
                            content = title_entry.get("content", "")
                            if isinstance(content, str):
                                lines = content.split("\n") 
                                for line in lines:
                                    line = line.strip()
                                    if line.lower().startswith("header"):  
                                        continue  
                                    for i in range(len(line)):
                                        if line[i].isalpha():  
                                            if i > 0 and line[i-1] == "-": 
                                                extracted_topic = line[i:].strip()  
                                                if extracted_topic.lower() == topic_lower:  
                                                    found_in_cfp = True
                                                    break
                                    if found_in_cfp:
                                        break           
                            if found_in_cfp:
                                break
                if found_in_program and found_in_cfp:
                    topic_source = "cfp and program"
                elif found_in_program:
                    topic_source = "program"
                elif found_in_cfp:
                    topic_source = "cfp"
        
        result.append({"year": year, "exists": exists, "topic_source": topic_source})
    
    return {"data": result}

@router.get("/{year}/topics")
async def get_topics(year: int):
    result = list_topics_collection.find_one({"year": year})
    if not result:
        return {"error": "Year not found"}
    return {"year": year, "topics": result["topics"]}

@router.get("/{startyear}/{endyear}/topics")
async def get_topics(startyear: int, endyear: int):
    topics = set()  

    for year in range(startyear, endyear + 1):
        result = list_topics_collection.find_one({"year": year})
        if result:
            topics.update(result["topics"])  

    return {"startyear": startyear, "endyear": endyear, "topics": list(topics)}

@router.get("/{year}/papers")
async def get_topics(year: int):
    result = papers_collection.find_one({"year": year})
    if not result:
        return {"error": "Year not found"}
    papers_titles = [paper["title"] for paper in result.get("papers", [])]
    return {"year": year, "papers_titles": papers_titles}

@router.get("/{startyear}/{endyear}/papers")
async def get_papers_titles(startyear: int, endyear: int):
    papers_titles = []  

    for year in range(startyear, endyear + 1):
        result = papers_collection.find_one({"year": year})
        if result:
            papers_titles.extend(paper["title"] for paper in result.get("papers", []))

    return {"startyear": startyear, "endyear": endyear, "papers_titles": papers_titles}

@router.get("/{year}/papers_info")
async def get_topics(year: int):
    result = papers_collection.find_one({"year": year})
    if not result:
        return {"error": "Year not found"}
    papers = [{"title":paper["title"],"doi":paper["doi"],"citation":paper["citation"]} for paper in result.get("papers", [])]
    return {"year": year, "papers": papers}

@router.get("/{startyear}/{endyear}/papers_info")
async def get_papers_info(startyear: int, endyear: int):
    papers = []  # 存储论文详细信息

    for year in range(startyear, endyear + 1):
        result = papers_collection.find_one({"year": year})
        if result:
            papers.extend(
                {
                    "title": paper["title"],
                    "doi": paper["doi"],
                    "citation": paper["citation"],
                    "year": year  # 添加年份信息，方便前端区分
                }
                for paper in result.get("papers", [])
            )

    return {"startyear": startyear, "endyear": endyear, "papers": papers}

@router.get("/{start_year}/{end_year}/topics-papers")
async def get_papers_topics_by_year(start_year: int, end_year: int):
    if start_year > end_year:
        return {"error": "Invalid year range. Start year should be less than or equal to end year."}
    result = []
    for year in range(start_year, end_year + 1):
        topics_result = list_topics_collection.find_one({"year": year})
        topics_count = len(topics_result["topics"]) if topics_result else 0
        papers_result = papers_collection.find_one({"year": year}) or {}
        papers_count = len(papers_result["papers"]) if papers_result else 0
        citation_sum = sum(paper.get("citation", 0) for paper in papers_result["papers"]) \
            if papers_result and "papers" in papers_result else 0
        papers = papers_result.get("papers", [])
        all_authors = set()
        for paper in papers:
            authors_text = paper.get("authors", "").strip()
            if not authors_text:
                continue  
            authors = [a.strip() for a in re.split(",| and ", authors_text) if a.strip()]
            all_authors.update(authors)
        authors_count= len(all_authors)
        result.append({"year": year, "topics": topics_count, "papers": papers_count,"citation": citation_sum, "authors":authors_count})
    return {"data": result}

@router.get("/{startyear}/{endyear}/papers-authors-network")
async def get_papers_authors_by_years(startyear: int, endyear: int):
    nodes = set()  
    edges = []  
    papers_list = []  

    for year in range(startyear, endyear + 1):
        result = papers_collection.find_one({"year": year})
        
        if not result or "papers" not in result:
            continue 
        
        papers = result["papers"]
        for paper in papers:
            authors_text = paper["authors"]
            
            if "," in authors_text and " and " in authors_text:
                authors = [a.strip() for a in re.split(",| and ", authors_text)]
            elif " and " in authors_text:
                authors = [a.strip() for a in authors_text.split(" and ")]
            elif authors_text.strip():
                authors = [authors_text.strip()]
            else:
                continue  
            
            authors = [author for author in authors if author]  
            
            for author in authors:
                nodes.add(author) 
            if len(authors) > 1:
                for i in range(len(authors) - 1):  
                    source = authors[i]
                    target = authors[i + 1]
                    edges.append({"source": source, "target": target, "paper": paper["title"],"paper_doi": paper["doi"]})
            else:  
                single_author = authors[0]
                edges.append({"source": single_author, "target": single_author, "paper": paper["title"],"paper_doi": paper["doi"]})
            
            papers_list.append({"title": paper["title"], "authors": paper["authors"], "year": year})

    return {
        "startyear": startyear,
        "endyear": endyear,
        "papers": papers_list,
        "graph": {
            "nodes": [{"id": node} for node in nodes],  
            "edges": edges
        }
    }
