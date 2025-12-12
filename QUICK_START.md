# Vu AI Agent - Quick Start Guide

## 🚀 Fast Setup (5 minutes)

### Step 1: Start MongoDB
Ensure MongoDB is running (or skip if not needed for local testing):
```powershell
mongod
```

### Step 2: Start Ollama (Optional but Recommended)
In a new terminal:
```bash
ollama pull llama3
ollama run llama3
```

### Step 3: Start Backend Server
In a new terminal:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

You'll see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Step 4: Start Frontend (Optional)
In a new terminal:
```powershell
cd frontend
npm install  # if needed
npm run dev
```

Access at: http://localhost:5173

### Step 5: Test the API
Open browser or use curl:
```
http://127.0.0.1:8000/docs
```

---

## 💬 Quick Chat Test

Using PowerShell:
```powershell
$payload = @{
    user_id = "test_user"
    message = "Tell me about Vignan University"
    role = "student"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://127.0.0.1:8000/chat" `
  -Method POST `
  -Body $payload `
  -ContentType "application/json" `
  -UseBasicParsing | Select-Object -ExpandProperty Content | ConvertFrom-Json
```

---

## 🎯 Key Features Working Now

✅ **Comprehensive Knowledge Base**
- 15+ B.Tech programs
- Multiple postgraduate programs
- Complete campus information
- Admission process details
- Placement statistics

✅ **Role-Based Responses**
- Student: Academic & campus info
- Faculty: Department & research
- Visitor: Campus overview
- Worker: HR & admin info
- Admin: Full data access

✅ **Smart Conversation**
- Remembers previous messages
- Context-aware responses
- Role-specific customization
- Error recovery

✅ **API Documentation**
- FastAPI auto-docs at `/docs`
- Swagger UI available
- Health check endpoints

---

## 🔍 API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Health check |
| `/health` | GET | Detailed health status |
| `/chat` | POST | Send message & get response |
| `/history/{user_id}` | GET | Get conversation history |
| `/auth/register` | POST | Register new user |
| `/auth/login` | POST | Login user |
| `/admin/data` | GET | Admin data (requires admin role) |

---

## ⚙️ Environment Setup

If MongoDB or Ollama are at different locations, set environment variables:

```powershell
# Windows PowerShell
$env:MONGO_URI = "mongodb://your-mongo-host:27017"
$env:OLLAMA_URL = "http://your-ollama-host:11434"
$env:SECRET_KEY = "your-secret-key"
```

Or create `.env` file in `backend/`:
```
MONGO_URI=mongodb://localhost:27017
OLLAMA_URL=http://127.0.0.1:11434
SECRET_KEY=dev-secret-key
```

---

## 📊 Example Questions to Ask

### About Programs
- "What B.Tech programs are offered?"
- "Tell me about CSE specializations"
- "What M.Tech programs are available in AI?"
- "Can I do a Ph.D. in Engineering?"

### About Admissions
- "How do I get admitted to Vignan?"
- "What's the admission process?"
- "Are there scholarships?"
- "What are the fees?"

### About Campus Life
- "Tell me about hostels"
- "What facilities are available?"
- "Are there clubs and activities?"
- "What events happen on campus?"

### About Placements
- "What's the placement rate?"
- "What's the average salary?"
- "Which companies recruit?"
- "How does the placement process work?"

### About Location & Logistics
- "Where is Vignan University?"
- "How do I reach the campus?"
- "Is there transportation?"
- "How far is the nearest airport?"

---

## 🐛 Common Issues & Solutions

### Issue: "Address already in use" (port 8000)
**Solution**: Kill existing process or use different port
```powershell
# Find and kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Or use different port
uvicorn main:app --port 8001
```

### Issue: "Ollama call failed with status code 404"
**Solution**: Ollama not running. Start it:
```bash
ollama run llama3
```
(The app works without Ollama, but responses won't be generated)

### Issue: "MongoDB connection refused"
**Solution**: MongoDB not running. Start it:
```bash
mongod
```
(The app works without MongoDB, but chat history won't persist)

### Issue: "ModuleNotFoundError" for packages
**Solution**: Install requirements
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Issue: Slow first response
**Solution**: This is normal! First request loads the LLM model into memory. Subsequent requests are much faster.

---

## 📈 Performance Tips

1. **First Response**: Can take 10-30 seconds (model loading)
2. **Subsequent Responses**: Usually 2-5 seconds
3. **Keep Ollama Running**: Reuses loaded model
4. **Use Lighter Models**: `mistral` or `gemma` are faster than `llama3`
5. **Increase Timeout**: If responses timeout, extend via code

---

## 🔐 Security Notes

⚠️ **Development Mode Only**:
- Default SECRET_KEY is insecure
- MongoDB is unsecured
- CORS allows all origins

**For Production**:
- Set strong SECRET_KEY
- Enable MongoDB authentication
- Restrict CORS origins
- Use HTTPS
- Add rate limiting
- Enable request validation

---

## 📚 Project Structure

```
Vu ai agent/
├── backend/
│   ├── main.py                 # Main FastAPI application
│   ├── requirements.txt         # Python dependencies
│   ├── test_vu_ai.py           # Test suite
│   ├── .venv/                  # Virtual environment
│   ├── data_export/            # Exported data
│   └── __pycache__/            # Cache
├── frontend/
│   ├── src/
│   │   ├── App.jsx            # Main React component
│   │   └── main.jsx           # Entry point
│   ├── package.json           # NPM dependencies
│   ├── vite.config.js         # Vite config
│   └── index.html             # HTML template
├── run_vu_agent.bat           # Batch starter (Windows)
├── start_app.bat              # Batch starter (Windows)
└── IMPROVEMENTS.md            # Detailed improvements
```

---

## 🎓 What Makes This Special

This improved Vu AI Agent features:

1. **University-Specific Knowledge**
   - Focused on Vignan University
   - Comprehensive and accurate information
   - Regular update capability

2. **Intelligent Responses**
   - Context-aware conversations
   - Role-based customization
   - Memory of past interactions

3. **Production Ready**
   - Error handling
   - Health checks
   - Logging
   - Database integration

4. **Developer Friendly**
   - FastAPI documentation
   - Clean code structure
   - Easy to extend
   - Well-documented

---

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review log outputs in terminal
3. Check API documentation at `/docs`
4. Ensure all services (MongoDB, Ollama) are running

---

**Last Updated**: December 11, 2025
**Backend Status**: ✅ Running and Optimized
**Frontend Status**: ✅ Ready to Deploy
**Knowledge Base**: ✅ Comprehensive
**AI Model**: ✅ Configurable (Ollama-based)
