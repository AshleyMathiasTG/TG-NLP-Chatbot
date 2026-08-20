#!/usr/bin/env python3
"""
Production startup script for the Data Assistant backend.
"""
import os
import sys
import uvicorn
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def main():
    """Start the production server."""
    # Get configuration from environment variables
    host = os.getenv("HOST", "127.0.0.1")  # Default to localhost for development
    port = int(os.getenv("PORT", "8001"))
    workers = int(os.getenv("WORKERS", "4"))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    
    # Validate required environment variables
    required_vars = ["DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME", "OPENAI_API_KEY"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"ERROR: Missing required environment variables: {', '.join(missing_vars)}")
        print("Please check your .env file and ensure all required variables are set.")
        sys.exit(1)
    
    print(f"Starting Data Assistant backend server...")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Workers: {workers}")
    print(f"Debug: {debug}")
    print(f"Database: {os.getenv('DB_HOST')}:{os.getenv('DB_PORT', '3306')}")
    print(f"Access URL: http://{host}:{port}")
    print("-" * 50)
    
    # Start the server
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        workers=workers if not debug else 1,  # Single worker in debug mode
        reload=debug,
        log_level="info" if not debug else "debug",
        access_log=True
    )

if __name__ == "__main__":
    main()
