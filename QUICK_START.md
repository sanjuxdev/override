# Override Application - Quick Start Guide

## 🚀 Application is Running!

### Access URLs
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 🔐 Authentication Setup

The application is running with NVIDIA AI connectivity, but you need to authenticate first.

### Option 1: Dev Demo Mode (Recommended for Development)

1. Open http://localhost:5173 in your browser
2. You'll see the Sign In page
3. Click the **"Continue as Operations Manager (Dev Demo)"** button at the bottom
4. You'll be automatically signed in and redirected to the dashboard

### Option 2: Supabase Authentication

If you have Supabase configured:
1. Enter your email and password
2. Click "Sign in"

## ✅ Verification

After signing in, you should see:
- Dashboard with operations overview
- No more 401 Unauthorized errors in the browser console
- Tasks, parcels, and inventory data loading correctly

## 🤖 AI Features

The following AI features are now active with NVIDIA build.nvidia.com:

- **Collaborative Task Planning**: AI-assisted logistics planning
- **Natural Language Constraints**: Parse user instructions into system constraints
- **Automated Plan Generation**: Generate optimized allocation plans
- **Explanation Generation**: AI-generated explanations for decisions

### LLM Configuration
- **Provider**: NVIDIA build.nvidia.com (Primary)
- **Model**: minimaxai/minimax-m3.1-flash
- **Fallback**: OpenRouter → OpenAI
- **Status**: ✅ Connected & Tested

## 🔧 Troubleshooting

### Still seeing 401 errors?
1. Make sure you clicked the "Dev Demo Bypass" button
2. Check that you see "Operations Manager" in the top right of the dashboard
3. Refresh the page (F5)

### Backend not responding?
```bash
# Check backend status
curl -H "Authorization: Bearer dev-demo-token" http://localhost:8000/api/v1/me

# Should return: {"id":"...","full_name":"Operations Manager",...}
```

### Frontend not loading?
```bash
# Check if frontend is running
curl http://localhost:5173

# Restart frontend if needed
cd /home/sanjuxdev/Desktop/override/frontend
npm run dev
```

## 📝 Next Steps

1. **Create a Task**: Go to Workspace and create a new collaborative task
2. **Add Constraints**: Use natural language to add business constraints
3. **Review AI Plans**: Let the AI generate and explain planning options
4. **Monitor Operations**: Track parcels, inventory, and approvals

## 🔗 Key Pages

- **/overview** - Operations dashboard
- **/workspace** - Collaborative tasks with AI
- **/logistics/map** - Real-time parcel tracking
- **/inventory** - Stock availability
- **/approvals** - Pending decisions

Enjoy exploring Override with AI-powered logistics planning!
