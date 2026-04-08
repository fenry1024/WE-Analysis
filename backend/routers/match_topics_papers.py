from fastapi import APIRouter
from backend.database import list_topics_collection, matched_topics_collection
import re

router = APIRouter()

@router.get("/{year}/topics-papers-bubble")
async def get_bubbles(year: int):
    result = matched_topics_collection.find_one({"year": year})
    if not result:
        return {"error": "Year not found"}
    bubbles = [{"topic": topic, "size": len(papers)} for topic, papers in result["topics"].items()]
    return {"year": year, "bubbles": bubbles}

@router.get("/{startyear}/{endyear}/topics-papers-bubble")
async def get_bubbles(startyear: int, endyear: int):
    bubbles = []
    
    for year in range(startyear, endyear + 1):
        result = matched_topics_collection.find_one({"year": year})
        if result:
            for topic, papers in result["topics"].items():
                existing_topic = next((b for b in bubbles if b["topic"] == topic), None)
                if existing_topic:
                    existing_topic["size"] += len(papers)
                else:
                    bubbles.append({"topic": topic, "size": len(papers)})

    return {"startyear": startyear, "endyear": endyear, "bubbles": bubbles}

@router.get("/{year}/topics-citation-bubble")
async def get_bubbles(year: int):
    result = matched_topics_collection.find_one({"year": year})
    if not result:
        return {"error": "Year not found"}
    bubbles = [
        {
            "topic": topic,
            "size": sum(paper.get("citation", 0) for paper in papers)  
        }
        for topic, papers in result["topics"].items()
    ]
    return {"year": year, "bubbles": bubbles}

@router.get("/{startyear}/{endyear}/topics-citation-bubble")
async def get_bubbles(startyear: int, endyear: int):
    bubbles = []
    
    for year in range(startyear, endyear + 1):
        result = matched_topics_collection.find_one({"year": year})
        if result:
            for topic, papers in result["topics"].items():
                total_citations = sum(paper.get("citation", 0) for paper in papers)
                existing_topic = next((b for b in bubbles if b["topic"] == topic), None)
                if existing_topic:
                    existing_topic["size"] += total_citations
                else:
                    bubbles.append({"topic": topic, "size": total_citations})

    return {"startyear": startyear, "endyear": endyear, "bubbles": bubbles}

@router.get("/{year}/topic")
async def get_topic(year: int,title: str):
    result = matched_topics_collection.find_one({"year": year})
    if not result:
        return {"error": "Year not found"}
    for topic, papers in result.get("topics", {}).items():
        for paper in papers:
            if paper.get("title") == title:
                return {"topic": topic}
    return {"error": "Paper title not found in any topic"}

@router.get("/{startyear}/{endyear}/topic")
async def get_topic(startyear: int, endyear: int, title: str):
    for year in range(startyear, endyear + 1):
        result = matched_topics_collection.find_one({"year": year})
        if result:
            for topic, papers in result.get("topics", {}).items():
                for paper in papers:
                    if paper.get("title") == title:
                        return {"topic": topic}

    return {"error": "Paper title not found in any topic"}

@router.get("/{topic}/linechart")
async def get_topics(topic: str):
    list_topics = list_topics_collection.find({}, {"year": 1, "topics": 1})
    years_data = {}
    for entry in list_topics:
        year = entry["year"]
        if topic not in entry["topics"]:
            years_data[year] = {"papers": 0, "citations": 0, "authors":0, "author_paper":[]}
        else:
            matched_topic = matched_topics_collection.find_one({"year": year}, {"topics": 1})
            if matched_topic and topic in matched_topic["topics"]:
                papers_list = matched_topic["topics"][topic]
                papers_count = len(papers_list)
                citations_sum = sum(paper["citation"] for paper in papers_list)
                all_authors = set()
                author_paper=[]
                for paper in papers_list:
                    authors_text = paper.get("authors", "").strip()
                    if not authors_text:
                        continue
                    authors = [a.strip() for a in re.split(",| and ", authors_text) if a.strip()] 
                    authors = [author for author in authors if author]
                    all_authors.update(authors)
                    author_paper.append({"authors": authors_text, "paper": paper["title"],"doi":paper["doi"]})
                authors_num=len(list(all_authors))
            else:
                papers_count = 0
                citations_sum = 0
                authors_num=0
                author_paper=[]

            years_data[year] = {"papers": papers_count, "citations": citations_sum, "authors":authors_num, "author_paper":author_paper}

    result = [{"year": year, "papers": data["papers"], "citations": data["citations"], "authors":data["authors"], "author_paper": data["author_paper"]} for year, data in sorted(years_data.items())]
    return {"data": result}

@router.get("/{year}/{topic}/papers")
async def get_papers(year: int, topic: str):
    record = matched_topics_collection.find_one({"year": year})
    if not record or topic not in record.get("topics", {}):
        return {"year": year, "topic": topic, "papers": []}   
    papers = record["topics"][topic]  
    result = [{
        "title": p["title"], 
        "authors": p.get("authors", []),  
        "doi": p["doi"], 
        "citation": p["citation"]
    } for p in papers]

    return {"year": year, "topic": topic, "papers": result}

@router.get("/{startyear}/{endyear}/{topic}/papers")
async def get_papers(startyear: int, endyear: int, topic: str):
    papers = []

    for year in range(startyear, endyear + 1):
        record = matched_topics_collection.find_one({"year": year})
        if record and topic in record.get("topics", {}):
            for p in record["topics"][topic]:
                papers.append({
                    "title": p["title"], 
                    "authors": p.get("authors", []),  
                    "doi": p["doi"], 
                    "citation": p["citation"],
                    "year": year  
                })

    return {"startyear": startyear, "endyear": endyear, "topic": topic, "papers": papers}
