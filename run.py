"""Certus entry point."""
import uvicorn
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    from certus.api.routes import app
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
