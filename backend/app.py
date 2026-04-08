from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from .routers import topics_papers, match_topics_papers,authors,update
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mounting the static file directory
app.mount("/static", StaticFiles(directory="static", html=True), name="static")


app.include_router(topics_papers.router, prefix="/topics_papers", tags=["T_P"])
app.include_router(match_topics_papers.router, prefix="/match_t_p", tags=["M_T_P"])
app.include_router(authors.router, prefix="/authors", tags=["Authors"])
app.include_router(update.router, prefix="/update", tags=["Update"])

@app.get("/")
async def root():
    return {"message": "API is running"}

@app.get("/WE-Analysis", response_class=HTMLResponse)
async def home():
    page_home_path = os.path.join("static", "page_home.html")
    with open(page_home_path) as f:
        return HTMLResponse(content=f.read(), status_code=200)

@app.get("/WE-Analysis/admin", response_class=HTMLResponse)
async def page_admin():
    page_admin_path = os.path.join("static", "page_admin.html")
    with open(page_admin_path) as f:
        return HTMLResponse(content=f.read(), status_code=200)

@app.get("/WE-Analysis/overall", response_class=HTMLResponse)
async def page_overall():
    page_overall_path = os.path.join("static", "page_overall.html")
    with open(page_overall_path) as f:
        return HTMLResponse(content=f.read(), status_code=200)

@app.get("/WE-Analysis/topics", response_class=HTMLResponse)
async def page_topics():
    page_topics_path = os.path.join("static", "page_topic.html")
    with open(page_topics_path) as f:
        return HTMLResponse(content=f.read(), status_code=200)





