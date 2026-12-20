import os

import uvicorn

from agentops.core.config import settings

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    reload = settings.app_env == "development" and "PORT" not in os.environ
    uvicorn.run("agentops.api.main:app", host="0.0.0.0", port=port, reload=reload)
