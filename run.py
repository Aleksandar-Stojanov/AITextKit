import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

def main():
    """
        Application entry point.
        Loads environment variables and starts the Uvicorn server
        with auto-reload for development.

        Reads HOST and PORT from .env file or uses defaults:
        - HOST: 127.0.0.1
        - PORT: 8000
        """
    host = os.getenv('HOST', '127.0.0.1')
    port = int(os.getenv('PORT', 8000))

    print("Starting Formality Detection API...")
    print(f"Server: http://{host}:{port}")

    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True
    )


if __name__ == "__main__":
    main()