from pymongo import MongoClient
from motor.motor_asyncio import AsyncIOMotorClient

mongo_path="mongodb://mongo:27017/"
DB_name="icwe_database"
authors_name="author"
topics_name="list_topics"
papers_name="papers_short"
match_name="matched_topics_tk_specter"

client = MongoClient(mongo_path)
db = client[DB_name] #  icwe_database
list_topics_collection = db[topics_name]
papers_collection = db[papers_name]
matched_topics_collection = db[match_name]
author_info=db[authors_name]
crawl_data_collection=db["icwe_all_data"]

async_client = AsyncIOMotorClient(mongo_path)
async_db = async_client[DB_name]
async_author_info = async_db[authors_name]  
async_matched_topics_collection=async_db[match_name]
async_papers_collection=async_db[papers_name]

print("Connected to MongoDB!")
