# Vu AI Agent - Deployment Guide

## 🚀 Deploy to Production

This guide will help you deploy the Vu AI Agent to make it accessible worldwide.

### Prerequisites

1. **GitHub Account** - Your code is already pushed
2. **MongoDB Atlas Account** - Free tier available
3. **Heroku Account** - For backend deployment
4. **Vercel Account** - For frontend deployment

---

## 1. Database Setup (MongoDB Atlas)

1. Go to [MongoDB Atlas](https://www.mongodb.com/atlas)
2. Create a free account and cluster
3. Get your connection string: `mongodb+srv://username:password@cluster.mongodb.net/vu_ai_agent`
4. Note down the connection string for later

---

## 2. Backend Deployment (Heroku)

### Prepare Backend for Heroku

1. **Install Heroku CLI** (if not installed):
   ```bash
   # Download from https://devcenter.heroku.com/articles/heroku-cli
   ```

2. **Login to Heroku**:
   ```bash
   heroku login
   ```

3. **Create Heroku App**:
   ```bash
   cd backend
   heroku create vu-ai-agent-backend
   ```

4. **Set Environment Variables**:
   ```bash
   heroku config:set LLM_PROVIDER=openai
   heroku config:set OPENAI_API_KEY=your_openai_api_key
   heroku config:set OPENAI_BASE_URL=https://openrouter.ai/api/v1
   heroku config:set MONGODB_URL=your_mongodb_atlas_connection_string
   heroku config:set SECRET_KEY=your_secure_secret_key
   ```

5. **Deploy Backend**:
   ```bash
   git push heroku main
   ```

6. **Check Deployment**:
   ```bash
   heroku logs --tail
   heroku open  # Opens your backend URL
   ```

Your backend will be available at: `https://vu-ai-agent-backend.herokuapp.com`

---

## 3. Frontend Deployment (Vercel)

### Prepare Frontend for Vercel

1. **Install Vercel CLI**:
   ```bash
   npm install -g vercel
   ```

2. **Login to Vercel**:
   ```bash
   vercel login
   ```

3. **Deploy Frontend**:
   ```bash
   cd frontend
   vercel --prod
   ```

4. **Set Environment Variable**:
   During deployment, set:
   ```
   VITE_API_URL=https://vu-ai-agent-backend.herokuapp.com
   ```

Your frontend will be available at: `https://your-project.vercel.app`

---

## 4. Final Configuration

1. **Update Frontend API URL** (if needed):
   - In Vercel dashboard, go to your project settings
   - Add environment variable: `VITE_API_URL=https://vu-ai-agent-backend.herokuapp.com`

2. **Test the Application**:
   - Visit your Vercel URL
   - Try chatting with the AI
   - Check if responses work

---

## 🌍 Your Vu AI Agent is Now Live!

- **Frontend URL**: `https://your-vercel-app.vercel.app`
- **Backend API**: `https://vu-ai-agent-backend.herokuapp.com`
- **API Docs**: `https://vu-ai-agent-backend.herokuapp.com/docs`

Share your frontend URL with the world! 🎉

---

## Troubleshooting

- **Backend not starting**: Check Heroku logs with `heroku logs --tail`
- **Frontend not loading**: Check Vercel deployment logs
- **API calls failing**: Verify the VITE_API_URL environment variable
- **Database issues**: Check MongoDB Atlas connection string

---

## Security Notes

- Never commit API keys to GitHub
- Use strong SECRET_KEY for JWT
- Consider adding rate limiting for production
- Monitor usage and costs