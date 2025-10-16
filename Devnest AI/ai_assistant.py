import os
import json
import requests

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "HTTP-Referer": "http://localhost:5000",  # Change if hosted elsewhere
    "Content-Type": "application/json"
}

def call_openrouter(messages, response_format="text", model="openai/gpt-4o", max_tokens=500, temperature=0.7):
    if not OPENROUTER_API_KEY:
        return "AI service is currently unavailable. Please check your API key configuration."

    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature
    }

    if response_format == "json":
        body["response_format"] = {"type": "json_object"}

    try:
        res = requests.post(OPENROUTER_URL, headers=headers, json=body)
        res.raise_for_status()
        return res.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"AI Error: {str(e)}"

def get_ai_response(message, context_type="general", user_role="student"):
    system_messages = {
        "general": f"You are DevNest AI, a helpful assistant for {user_role}s.",
        "study": f"You are a study assistant helping {user_role}s learn effectively.",
        "job": f"You are a career counselor for {user_role}s.",
        "code": f"You are a coding mentor helping {user_role}s."
    }

    messages = [
        {"role": "system", "content": system_messages.get(context_type, system_messages["general"])},
        {"role": "user", "content": message}
    ]
    return call_openrouter(messages)

def analyze_resume(resume_text):
    prompt = f"""
    Analyze this resume and provide constructive feedback:

    {resume_text}

    Return a JSON with:
    strengths, improvements, suggestions, rating (1-10)
    """

    messages = [{"role": "user", "content": prompt}]
    try:
        result = call_openrouter(messages, response_format="json")
        return json.loads(result)
    except Exception as e:
        return {"error": f"Analysis failed: {str(e)}"}

def generate_study_summary(content, content_type="text"):
    prompt = f"""
    Create a comprehensive study summary from this {content_type}:

    {content}

    Return JSON with:
    concepts, definitions, questions, takeaways
    """
    messages = [{"role": "user", "content": prompt}]
    try:
        result = call_openrouter(messages, response_format="json")
        return json.loads(result)
    except Exception as e:
        return {"error": f"Summary generation failed: {str(e)}"}

def generate_interview_questions(job_title, company=""):
    prompt = f"""
    Generate 10 interview questions for a {job_title} position{' at ' + company if company else ''}.

    Return JSON with:
    technical, behavioral, company, general
    """
    messages = [{"role": "user", "content": prompt}]
    try:
        result = call_openrouter(messages, response_format="json")
        return json.loads(result)
    except Exception as e:
        return {"error": f"Question generation failed: {str(e)}"}
