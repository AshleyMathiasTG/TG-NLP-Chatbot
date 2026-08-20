# Environment Configuration Setup

## Option 1: Using Startup Scripts (Recommended)

### Windows Command Prompt
```bash
cd backend
start_server.bat
```

### PowerShell
```powershell
cd backend
.\start_server.ps1
```

## Option 2: Manual .env File (For Production)

Create a `.env` file in the `backend` directory with the following content:

```env
# Database Configuration (REQUIRED)
DB_HOST=10.60.20.8
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_database_password
DB_NAME=cement_factory_db

# LLM Configuration (REQUIRED)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-3.5-turbo
LLM_TEMP_SQL=0.1
LLM_TEMP_NL=0.3

# Application Configuration
DEBUG=true
TESTING=false
MAX_RETRIES=2
REQUEST_TIMEOUT=30
MAX_SHORT_TERM_MEMORY=10
MAX_LONG_TERM_RETRIEVAL=5
```

**Note:** The `.env` file is in `.gitignore` to protect sensitive credentials. Use the startup scripts for development.

## Option 3: Manual Environment Variables

### PowerShell
```powershell
$env:DB_HOST="10.60.20.8"
$env:DB_PORT="3306"
$env:DB_USER="root"
$env:DB_PASSWORD="your_database_password"
$env:DB_NAME="cement_factory_db"
$env:OPENAI_API_KEY="your_openai_api_key_here"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Command Prompt
```cmd
set DB_HOST=10.60.20.8
set DB_PORT=3306
set DB_USER=root
set DB_PASSWORD=your_database_password
set DB_NAME=cement_factory_db
set OPENAI_API_KEY=your_openai_api_key_here
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Testing the Configuration

Run the test script to verify everything is configured correctly:

```bash
python test_db.py
```

You should see:
```
[OK] Connected successfully!
[OK] Sample query successful: 50 employees found
[SUCCESS] Database setup is working correctly!
```

## Troubleshooting

### Database Connection Issues
- Ensure MySQL is accessible at `10.60.20.8:3306`
- Verify the `cement_factory_db` database exists
- Check firewall settings if connecting to remote database

### API Key Issues
- Verify the OpenAI API key is valid
- Check for any typos in the key
- Ensure you have sufficient API credits

### Module Not Found Error
- Make sure you're in the `backend` directory when running commands
- Use `cd backend` before starting the server

