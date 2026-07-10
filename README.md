# AI-Powered Data Analysis Agent

An intelligent data analysis agent built with Python and AWS Bedrock that analyzes CSV datasets and answers questions through multi-turn conversation.

## Live API
## Endpoints

### Health Check
```bash
curl https://9t20pm6uic.execute-api.us-east-1.amazonaws.com/prod/health
```

### Upload CSV and Get Initial Analysis
```bash
curl -X POST \
  https://9t20pm6uic.execute-api.us-east-1.amazonaws.com/prod/upload \
  -F "file=@your-data.csv"
```

### Ask Follow-up Questions
```bash
curl -X POST \
  https://9t20pm6uic.execute-api.us-east-1.amazonaws.com/prod/query \
  -H "Content-Type: application/json" \
  -d '{"session_id":"YOUR_SESSION_ID","question":"Which month had the highest sales?"}'
```

## Tech Stack
- **Runtime:** Python 3.11
- **Framework:** FastAPI + Mangum
- **AI Model:** AWS Bedrock (Claude Haiku)
- **Storage:** AWS S3
- **Deployment:** AWS Lambda + API Gateway
- **Container:** Docker (linux/amd64) + ECR
- **Data Processing:** Pandas

## Features
- Upload any CSV file for instant AI analysis
- Multi-turn conversation — ask follow-up questions about your data
- Automatic statistical analysis (row counts, distributions, missing values)
- AI-generated insights and recommendations
- Session-based context retention across queries
