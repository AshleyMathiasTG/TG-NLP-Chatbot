# 🚀 Quick Start Guide - NL-SQL Chatbot

## ✅ Final Solution - Working Setup

### **Step 1: Create .env File (ONE TIME ONLY)**

```bash
cd backend
python create_env.py
```

This creates a `.env` file with all your database and API credentials.

### **Step 2: Start the Backend Server**

```bash
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The server will automatically load configuration from the `.env` file.

### **Step 3: Start the Frontend (in a new terminal)**

```bash
cd frontend
npm start
```

### **Step 4: Access the Application**

Open your browser and navigate to:
```
http://localhost:3000
```

## ✅ Verified Working

Your chatbot is now fully functional and can handle queries like:
- "Show me all plants"
- "Which employees work in Plant 1?"
- "Create a chart showing production by shifts"
- "What machines need maintenance?"

## 🔍 Testing

### Test Database Connection
```bash
cd backend
python test_db.py
```

### Test Full Workflow
```bash
cd backend  
python debug_test.py
```

### Test API Endpoint
```powershell
$body = @{text="Show me all plants"; session_id="test123"; preferred_language="en"} | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/chat" -Method POST -ContentType "application/json" -Body $body
```

## 📋 Current Configuration

- **Database**: cement_factory_db @ 10.60.20.8:3306
- **OpenAI Model**: gpt-3.5-turbo
- **Backend Port**: 8000
- **Frontend Port**: 3000

## 🔒 Security Notes

The `.env` file contains sensitive credentials. It is automatically ignored by git (.gitignore).

**DO NOT** commit the `.env` file to version control!

## 🆘 Troubleshooting

### "No SQL query to validate" error
**Solution**: Make sure the `.env` file exists and run:
```bash
python create_env.py
```
Then restart the server.

### Database connection issues
**Solution**: Verify the database is accessible:
```bash
python test_db.py
```

### Module not found errors
**Solution**: Make sure you're in the `backend` directory:
```bash
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 🎉 Success Indicators

When everything is working, you should see:
- Backend: "INFO: Application startup complete"
- Health check returns: `{"status":"healthy","message":"NL-SQL Chatbot is running"}`
- Test query returns SQL and results
- Frontend connects and displays the chat interface

## 📚 Additional Resources

- **Complete Setup**: `SETUP_COMPLETE.md`
- **Environment Setup**: `ENV_SETUP.md`
- **Sample Questions**: See suggested questions in the frontend

---

**You're all set! Enjoy your NL-SQL Chatbot! 🎊**

