import boto3
import json
import os
import uuid
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from mangum import Mangum
from pydantic import BaseModel
from io import StringIO

app = FastAPI(title="Data Analysis Agent")

bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
s3 = boto3.client("s3")

S3_BUCKET = os.environ.get("S3_BUCKET", "doc-qa-api-riya")
MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"

sessions = {}

class QueryRequest(BaseModel):
    session_id: str
    question: str

def analyze_dataframe(df: pd.DataFrame) -> dict:
    analysis = {
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "summary": df.describe(include="all").fillna("").astype(str).to_dict(),
        "missing_values": df.isnull().sum().to_dict(),
        "sample": df.head(5).fillna("").astype(str).to_dict(orient="records")
    }
    return analysis

def ask_bedrock(question: str, context: str, history: list) -> str:
    messages = history + [{"role": "user", "content": question}]
    
    system_prompt = f"""You are an expert data analyst. You have been given a dataset with the following analysis:

{context}

Answer questions about this data clearly and concisely. Provide insights, trends, and recommendations where relevant."""

    response = bedrock.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1000,
            "system": system_prompt,
            "messages": messages
        })
    )
    result = json.loads(response["body"].read())
    return result["content"][0]["text"]

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "data-analysis-agent"}

@app.post("/upload")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    session_id = str(uuid.uuid4())
    contents = await file.read()
    
    try:
        df = pd.read_csv(StringIO(contents.decode("utf-8")))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid CSV: {str(e)}")

    analysis = analyze_dataframe(df)
    context = json.dumps(analysis, indent=2)

    s3.put_object(
        Bucket=S3_BUCKET,
        Key=f"agent-sessions/{session_id}/data.csv",
        Body=contents
    )

    sessions[session_id] = {
        "context": context,
        "history": [],
        "filename": file.filename
    }

    initial_insight = ask_bedrock(
        "Give me a brief overview of this dataset including key statistics and any notable patterns.",
        context,
        []
    )

    sessions[session_id]["history"].append({
        "role": "user",
        "content": "Give me a brief overview of this dataset including key statistics and any notable patterns."
    })
    sessions[session_id]["history"].append({
        "role": "assistant",
        "content": initial_insight
    })

    return {
        "session_id": session_id,
        "filename": file.filename,
        "rows": analysis["rows"],
        "columns": analysis["columns"],
        "initial_insight": initial_insight
    }

@app.post("/query")
async def query_data(request: QueryRequest):
    if request.session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found. Please upload a CSV first.")

    session = sessions[request.session_id]
    
    answer = ask_bedrock(
        request.question,
        session["context"],
        session["history"]
    )

    session["history"].append({"role": "user", "content": request.question})
    session["history"].append({"role": "assistant", "content": answer})

    return {
        "session_id": request.session_id,
        "question": request.question,
        "answer": answer
    }

handler = Mangum(app, lifespan="off", api_gateway_base_path="/prod")
