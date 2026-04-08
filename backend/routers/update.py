
from fastapi import APIRouter
from backend.database import matched_topics_collection, author_info,async_author_info,async_matched_topics_collection,async_papers_collection
import re
import requests
import asyncio
from fastapi import BackgroundTasks
from pydantic import BaseModel

router = APIRouter()

@router.put("/{year}/{title}/updated_topic")
async def update_paper_topic(year: int, title: str, new_topic: str):
    year_data = matched_topics_collection.find_one({"year": year})
    if not year_data:
        return {"error": "Year not found"}
    topics = year_data.get("topics", {})
    old_topic = None
    temp_data = None
    for topic, papers in topics.items():
        for paper in papers:
            if paper.get("title") == title:
                old_topic = topic
                temp_data = paper
                break
        if old_topic:
            break  
    if not old_topic:
        return {"error": "Paper title not found in any topic"}
    if not temp_data:
        return {"error": "Failed to extract paper data"}

    authors_text = temp_data.get("authors", "").strip()
    if "," in authors_text and " and " in authors_text:
        authors = [a.strip() for a in re.split(",| and ", authors_text)]
    elif " and " in authors_text:
        authors = [a.strip() for a in authors_text.split(" and ")]
    else:
        authors = [authors_text] if authors_text else []
    
    topics[old_topic] = [p for p in topics[old_topic] if p["title"] != title]
    if not topics[old_topic]:
        del topics[old_topic]
    if new_topic in topics:
        topics[new_topic].append(temp_data)
    else:
        topics[new_topic] = [temp_data]  
    matched_topics_collection.update_one(
        {"year": year},
        {"$set": {"topics": topics}}
    )
    # Update author_info 
    for author in authors:
        author_data = author_info.find_one({"author": author})
        if not author_data:
            continue

        year_str = str(year)
        year_data = author_data.get("years", {}).get(year_str, {})
        author_papers = year_data.get("papers", [])
        author_topics = year_data.get("topics", [])

        if len(author_papers) == 1:
            author_topics = [new_topic if t == old_topic else t for t in author_topics]
        else:
            author_paper_titles = {p["title"] for p in author_papers}
            still_has_old_topic_papers = any(
                p["title"] != title and p["title"] in author_paper_titles for p in topics.get(old_topic, [])
            )
            if not still_has_old_topic_papers:
                author_topics = [t for t in author_topics if t != old_topic]
            if new_topic not in author_topics:
                author_topics.append(new_topic)
        author_topics = list(set(author_topics))
        author_info.update_one(
            {"author": author},
            {"$set": {f"years.{year_str}.topics": author_topics}}
        )

    return {"message": "Topic updated successfully", "new_topic": new_topic}

# New data
class YearRequest(BaseModel):
    year: int 
@router.post("/update_year")
async def update_year(request: YearRequest):
    import backend.fetch_data.main as processing_new_data
    import backend.fetch_data.config as set
    from backend.fetch_data.main import NoDataFoundError
    try:
        set.current_year = request.year
        print(f" Updated current_year to: {set.current_year}", flush=True)
        print(" Analysis-processing for new data", flush=True)
        processing_new_data.match_papers_to_topics()  
        return {"message": f"Data from {request.year} processing completed!"}
    except NoDataFoundError as e:
        return {"message": str(e)}#Exception raised when no data is found for the specified year.
    except Exception as e:
        return {"error": f"{e}"}

# Update citation
async def get_citation_count_from_opencitations(doi):
    base_url = "https://opencitations.net/index/api/v2/citation-count/doi:"
    url = base_url + doi
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            if data and 'count' in data[0]:
                return int(data[0]['count'])
        return 0
    except Exception:
        return 0

update_status = {"status": "idle"}
@router.post("/update_citation")
async def update_doi(background_tasks: BackgroundTasks):
    async def update_papers_citations():
        async for doc in async_papers_collection.find():
            print(f"Paper Collection - Processing year: {doc.get('year')}...", flush=True)
            updates1 = []
            papers1 = doc.get("papers", [])
            for paper1 in papers1:
                if "doi" in paper1:
                    doi1 = paper1["doi"].replace("https://doi.org/", "")
                    new_citation1 = await get_citation_count_from_opencitations(doi1)
                    if new_citation1 > paper1["citation"]:
                        print(f"papers collection: DOI {doi1} old citation: {paper1['citation']} new citation: {new_citation1}", flush=True)
                        updates1.append((paper1["title"], new_citation1))
            
            for title1, new_citation1 in updates1:
                await async_papers_collection.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {f"papers.$[elem].citation": new_citation1}},
                    array_filters=[{"elem.title": title1}]
                )
            print("Finished citation update in papers collection", flush=True)
    async def update_matched_citations():
        async for doc in async_matched_topics_collection.find():
            print(f"Matched Collection - Processing year: {doc.get('year')}...", flush=True)
            updates = []
            topics = doc.get("topics", {})
            for topic, papers in topics.items():
                
                for paper in papers:
                    if "doi" in paper:
                        doi = paper["doi"].replace("https://doi.org/", "")
                        new_citation = await get_citation_count_from_opencitations(doi)  
                        if new_citation > paper["citation"]:
                            print(f"matched_collection: DOI {doi} old citation: {paper['citation']} new citation: {new_citation}", flush=True)
                            updates.append((topic, paper["title"], new_citation))

            for topic, title, new_citation in updates:
                await async_matched_topics_collection.update_one(
                    {"_id": doc["_id"], f"topics.{topic}.title": title},  
                    {"$set": {f"topics.{topic}.$.citation": new_citation}}  
                )
            print("Finished citation update in matched collection", flush=True)
    async def update_author_info():
        async for doc in async_author_info.find():
            print(f"Author Collection - Processing Author: {doc.get('author')}...", flush=True)
            author_updates = []
            for year, year_data in doc.get("years", {}).items():
                if "papers" in year_data:
                    for paper in year_data["papers"]:
                        if "doi" in paper:
                            doi = paper["doi"].replace("https://doi.org/", "")
                            new_citation = await get_citation_count_from_opencitations(doi)
                            if new_citation > paper["citation"]:
                                print("author_colletion: "+doi+". old citation: "+str(paper["citation"])+". New citation: "+str(new_citation),flush=True)
                                author_updates.append((year, paper["title"], new_citation))
            
            for year, title, new_citation in author_updates:
                await async_author_info.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {f"years.{year}.papers.$[elem].citation": new_citation}},
                    array_filters=[{"elem.title": title}]
                )
            print("Finished citation from update_author_info ",flush=True)
    async def run_update():
        global update_status
        update_status["status"] = "processing"
        await asyncio.gather(
            update_matched_citations(),
            update_papers_citations(),
            update_author_info()
        )
        update_status["status"] = "done"
        print("DOI citations updated successfully")
    background_tasks.add_task(run_update)  
    return {"message": "Update started, check status later"}
    #return {"message": "DOI citations updated successfully"}
@router.get("/update_citation/status")
async def get_update_status():
    return update_status