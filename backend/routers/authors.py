from fastapi import APIRouter
from backend.database import matched_topics_collection, author_info,papers_collection
import re

def get_latest_year():
    years = papers_collection.distinct("year")
    num_year=len(years)
    if num_year<10:
        return 2024
    else:
        return max(years) if years else 2024  

router = APIRouter()

@router.get("/get_current_year")
async def get_current_year():
    CURRENT_YEAR = get_latest_year()
    return {"current_year": CURRENT_YEAR}

@router.get("/{author}/papers-topics")
async def get_papers_topics_by_author(author: str):
    result = author_info.find_one({"author": author})
    if not result:
        return {"error": "Author not found"}
    all_topics = set()  
    all_papers = []
    for year_data in result.get("years", {}).values():
        all_topics.update(year_data.get("topics", []))
        for paper in year_data.get("papers", []):
                all_papers.append({
                    "title": paper.get("title", "Unknown Title"),  
                    "doi": paper.get("doi", "No DOI Available")   
                })
    return {
        "author": author,
        "topics": list(all_topics),  
        "papers": all_papers 
    }

@router.get("/authors")
async def get_authors():
    try:
        authors = author_info.distinct("author")  
        if not authors:
            return {"error": "No authors found"}
        return {"authors": authors}
    except Exception as e:
        return {"error": str(e)}

@router.get("/{topic}/authors")
async def get_authors_by_topic(topic: str):
    try:
        all_authors = set()  
        all_years = matched_topics_collection.find()
        for year_data in all_years:
            if "topics" in year_data and topic in year_data["topics"]:
                papers = year_data["topics"][topic]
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
                    all_authors.update(authors)

        if not all_authors:
            return {"error": "No authors found for the given topic"}

        return {"topic": topic, "authors": list(all_authors)}

    except Exception as e:
        return {"error": str(e)}

@router.get("/search")
async def search_authors(query: str = ""):
    regex_query = {"author": {"$regex": query, "$options": "i"}}
    authors = list(author_info.find(regex_query, {"author": 1, "_id": 0}).limit(20))  
    return {"authors": [author["author"] for author in authors]}

@router.get("/{topic}/search")
async def search_authors(topic: str,query: str = ""):
    try:
        all_authors = set() 
        all_years = matched_topics_collection.find()
        for year_data in all_years:
            if "topics" in year_data and topic in year_data["topics"]:
                papers = year_data["topics"][topic]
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
                    all_authors.update(authors)

        if not all_authors:
            return {"error": "No authors found for the given topic"}

        filtered_authors = [author for author in all_authors if re.search(query, author, re.IGNORECASE)]
        return {"authors": filtered_authors}
    except Exception as e:
        return {"error": str(e)}

@router.get("/{author}/lineChart")
async def get_author_info(author: str):
    CURRENT_YEAR = get_latest_year()
    result = author_info.find_one({"author": author})
    if not result:
        return {"error": "Author not found!!!"}
    years_range = list(range(2015, CURRENT_YEAR+1))
    data = {
        "author": author,
        "chartData": []
    }
    for year in years_range:
        year_str = str(year)
        year_data = result.get("years", {}).get(year_str, {})
        papers = year_data.get("papers", [])
        papers_count = len(papers)
        topics_count = len(year_data.get("topics", []))
        citations = sum(paper.get("citation", 0) for paper in papers)
        #citations = year_data.get("citations", 0)
        #citations_sum = sum(map(int, citations))
        data["chartData"].append({
            "year": year,
            "papers": papers_count,
            "topics": topics_count,
            "citations": citations
        })
    
    return data

@router.get("/{author}/{topic}/lineChart")
async def get_author_papers_by_topic(author: str, topic: str):
    CURRENT_YEAR = get_latest_year()
    try:
        years_range = list(range(2015, CURRENT_YEAR + 1))
        data = {
            "author": author,
            "topic": topic,
            "chartData": []
        }

        for year in years_range:
            papers_count = 0
            citations_sum = 0
            papers_info = []
            chart_entry = {
                "year": year,
                "papers": 0,
                "citations": 0
            }
            result = matched_topics_collection.find_one({"year": year})
            if result and "topics" in result and topic in result["topics"]:
                papers = result["topics"][topic]
                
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

                    if author in authors:
                        papers_count += 1
                        citations = paper.get("citation", 0)  
                        citations_sum += citations if citations else 0
                        papers_info.append({
                            "title": paper.get("title", "Unknown"),
                            "doi": paper.get("doi", "N/A"),
                            "citation": paper.get("citation","")
                        })
                
                chart_entry["papers"] = papers_count
                chart_entry["citations"] = citations_sum
                chart_entry["papersInfo"] = papers_info

            data["chartData"].append(chart_entry)

        return data

    except Exception as e:
        return {"error": str(e)}

@router.get("/{author}/{year}/topics-papers")
async def get_author_infolist(author: str, year: int):
    result = author_info.find_one({"author": author})
    if not result:
        return {"error": "Author not found"}
    year_str = str(year)
    year_data = result.get("years", {}).get(year_str, {})

    return {
        "author": author,
        "year": year,
        "topics": year_data.get("topics", []),
        "papers": [
            {"title": paper["title"], "citation": paper["citation"], "doi": paper["doi"]}
            for paper in year_data.get("papers", [])
        ]
    }

@router.get("/{year}/{topic}/papers-authors-network")
async def get_papers_authors_by_year_topic(year: int, topic: str):
    result = matched_topics_collection.find_one({"year": year})
    if not result or topic not in result["topics"]:
        return {"error": "Year or topic not found"}
    papers = result["topics"][topic]
    nodes = set()
    edges = []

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
            for i in range(len(authors)-1):
                source = authors[i]
                target = authors[i + 1]#target = authors[(i + 1) % len(authors)]  
                edges.append({"source": source, "target": target, "paper": paper["title"]})
    nodes_list = list(nodes)
    return {
        "year": year,
        "topic": topic,
        "papers": [{"title": paper["title"], "authors": paper["authors"]} for paper in papers],
        "graph": {
            "nodes": [{"id": node} for node in nodes_list],
            "edges": edges
        }
    }

@router.get("/{startyear}/{endyear}/{topic}/papers-authors-network")
async def get_papers_authors_by_years(startyear: int, endyear: int, topic: str):
    nodes = set()  
    edges = []  
    papers_list = []  

    for year in range(startyear, endyear + 1):
        result = matched_topics_collection.find_one({"year": year})
        
        if not result or topic not in result.get("topics", {}):
            continue  
        
        papers = result["topics"][topic]
        edge_count = {}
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
        "topic": topic,
        "papers": papers_list,
        "graph": {
            "nodes": [{"id": node} for node in nodes],  
            "edges": edges
        }
    }

@router.get("/{year}/authors-year")
async def get_authors_by_years(year: int):
    result = papers_collection.find_one({"year": year})
    papers = result.get("papers", [])
    all_authors = set()
    co_authors= []
    sole_authors=[]
    for paper in papers:
        authors_text = paper.get("authors", "").strip()
        if not authors_text:
            continue
        authors = [a.strip() for a in re.split(",| and ", authors_text) if a.strip()] 
        authors = [author for author in authors if author]
        all_authors.update(authors)
        if len(authors) > 1:
            co_authors.append({"authors": authors_text, "paper": paper["title"],"doi":paper["doi"]})
        else:
            sole_authors.append({"authors": authors_text, "paper": paper["title"],"doi":paper["doi"]})
    return {"authors": list(all_authors), "num_authors":len(list(all_authors)),"co-authors": co_authors, "sole-authors": sole_authors}
