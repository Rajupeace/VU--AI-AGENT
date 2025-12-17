# Vu AI Agent Complete Deployment Guide

## Overview
This guide will help you deploy the Vu AI Agent (frontend + backend + database) to make it accessible worldwide.

## Prerequisites
- Heroku CLI installed
- Vercel CLI installed (`npm install -g vercel`)
- GitHub account
- OpenRouter API key
- MongoDB Atlas account (free tier available)

---

## 1. Database Setup (MongoDB Atlas)

### Step 1: Create MongoDB Atlas Account
1. Go to [MongoDB Atlas](https://www.mongodb.com/atlas)
2. Sign up for a free account
3. Create a new project called "Vu-AI-Agent"

### Step 2: Create Database Cluster
1. Click "Build a Database" → "M0 Cluster" (Free)
2. Choose your preferred cloud provider and region
3. Click "Create Cluster" (takes 5-10 minutes)

### Step 3: Set up Database Access
1. Go to "Database Access" → "Add New Database User"
2. Choose "Password" authentication
3. Create username: `vuaiadmin`
4. Generate a strong password
5. Set user privileges to "Read and write to any database"

### Step 4: Configure Network Access
1. Go to "Network Access" → "Add IP Address"
2. Choose "Allow Access from Anywhere" (0.0.0.0/0)
3. Click "Confirm"

### Step 5: Get Connection String
1. Go to "Clusters" → "Connect"
2. Choose "Connect your application"
3. Select "Python" driver
4. Copy the connection string
5. Replace `<password>` with your database user password
6. Replace `<database>` with `vu_ai_agent`

**Your MongoDB URL should look like:**
```
mongodb+srv://vuaiadmin:your_password@cluster0.xxxxx.mongodb.net/vu_ai_agent?retryWrites=true&w=majority
```

---

## 2. Backend Deployment (Heroku)

### Step 1: Prepare Backend for Deployment
✅ Already completed - backend code is in `vu-ai-backend-deploy` directory

### Step 2: Authenticate with Heroku
```bash
cd "c:\Users\rajub\OneDrive\Desktop\vu-ai-backend-deploy"
.\heroku.exe login
```
*This will open your browser for authentication*

### Step 3: Deploy Backend
```bash
git push heroku main
```

### Step 4: Configure Environment Variables
```bash
# Set LLM Provider
.\heroku.exe config:set LLM_PROVIDER=openrouter

# Set OpenRouter API Key (get from https://openrouter.ai/)
.\heroku.exe config:set OPENROUTER_API_KEY=your_actual_openrouter_api_key

# Set MongoDB Connection String
.\heroku.exe config:set MONGODB_URL=mongodb+srv://vuaiadmin:your_password@cluster0.xxxxx.mongodb.net/vu_ai_agent?retryWrites=true&w=majority

# Set JWT Secret Key (generate a random string)
.\heroku.exe config:set SECRET_KEY=your_random_secret_key_here_generate_a_long_random_string
```

### Step 5: Verify Backend Deployment
```bash
# Check logs
.\heroku.exe logs --tail

# Open app in browser
.\heroku.exe open

# Test health endpoint
curl https://vu-ai-agent-backend.herokuapp.com/health
```

---

## 3. Frontend Deployment (Vercel)

### Step 1: Install Vercel CLI
```bash
npm install -g vercel
```

### Step 2: Deploy Frontend
```bash
cd "c:\Users\rajub\OneDrive\Desktop\Vu ai agent\frontend"
vercel --prod
```

### Step 3: Configure Frontend Environment
1. Go to [Vercel Dashboard](https://vercel.com/dashboard)
2. Find your deployed project
3. Go to Settings → Environment Variables
4. Add: `VITE_API_URL=https://vu-ai-agent-backend.herokuapp.com`
5. Redeploy the frontend

---

## 4. Testing Your Deployment

### Backend Tests
```bash
# Health check
curl https://vu-ai-agent-backend.herokuapp.com/health

# Test chat endpoint
curl -X POST https://vu-ai-agent-backend.herokuapp.com/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello","user_id":"test","role":"student"}'
```

### Frontend Test
- Open your Vercel deployment URL
- Try sending a message in the chat interface

---

## 5. Troubleshooting

### Common Issues

**Heroku Deployment Fails:**
```bash
# Check build logs
.\heroku.exe logs --tail

# Check app status
.\heroku.exe ps
```

**Database Connection Issues:**
- Verify MongoDB URL is correct
- Check if IP whitelist allows Heroku (0.0.0.0/0)
- Ensure database user has correct permissions

**Frontend API Connection Issues:**
- Verify `VITE_API_URL` is set correctly in Vercel
- Check browser console for CORS errors
- Ensure backend is running and accessible

**Environment Variables:**
```bash
# Check Heroku config
.\heroku.exe config

# Check Vercel environment variables in dashboard
```

---

## 6. Production Checklist

- [ ] MongoDB Atlas cluster created and configured
- [ ] Database user created with read/write permissions
- [ ] Network access configured (0.0.0.0/0)
- [ ] OpenRouter API key obtained
- [ ] Heroku app created and backend deployed
- [ ] All Heroku environment variables set
- [ ] Backend health check passes
- [ ] Frontend deployed to Vercel
- [ ] Frontend `VITE_API_URL` configured
- [ ] End-to-end testing completed
- [ ] Chat functionality verified

---

## 7. URLs After Deployment

- **Backend API:** `https://vu-ai-agent-backend.herokuapp.com`
- **Frontend App:** Your Vercel deployment URL (e.g., `https://vu-ai-agent.vercel.app`)
- **Database:** MongoDB Atlas cluster

## 8. Cost Information

- **Heroku:** Free tier available (550-1000 hours/month)
- **Vercel:** Free tier with generous limits
- **MongoDB Atlas:** Free tier (512MB storage)
- **OpenRouter:** Pay-per-use pricing

---

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review Heroku/Vercel logs
3. Verify all environment variables are set correctly
4. Test database connectivity locally first

Your Vu AI Agent will be accessible worldwide once deployed!
