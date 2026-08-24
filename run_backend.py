import uvicorn
from juno_core.config import settings

if __name__ == "__main__":
    print(f"Starting JunoAgent 3.0 Core Backend on http://{settings.host}:{settings.port}")
    uvicorn.run("juno_core.main:app", host=settings.host, port=settings.port, reload=True, reload_dirs=["juno_core"])
