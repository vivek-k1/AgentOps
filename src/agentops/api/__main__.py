import uvicorn

from agentops.core.config import settings

if __name__ == "__main__":
    uvicorn.run("agentops.api.main:app", host="0.0.0.0", port=8000, reload=settings.app_env == "development")
