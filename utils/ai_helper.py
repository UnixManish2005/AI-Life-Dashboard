"""
AI integration using OpenRouter API.
Provides expense analysis, productivity insights, and chat assistant.
"""

import os
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "openrouter/auto"   # free tier model

HEADERS = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type":  "application/json",
    "HTTP-Referer":  "https://ai-life-dashboard.app",
    "X-Title":       "AI Life Dashboard",
}


def _call_api(messages: list, max_tokens: int = 800) -> str:
    """Low-level API call. Returns assistant text or error string."""
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_openrouter_api_key_here":
        return (
            "⚠️ OpenRouter API key not configured. "
            "Add your key to the .env file to enable AI features."
        )
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.7,
    }
    try:
        resp = requests.post(API_URL, headers=HEADERS, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except requests.exceptions.Timeout:
        return "⚠️ Request timed out. Please try again."
    except requests.exceptions.HTTPError as e:
        return f"⚠️ API error: {e.response.status_code} – {e.response.text[:200]}"
    except Exception as e:
        return f"⚠️ Unexpected error: {e}"


def get_ai_response(prompt: str, system: str = "") -> str:
    """Single-turn AI response."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return _call_api(messages)


def chat_with_memory(user_message: str) -> str:
    """Multi-turn chat using session_state conversation history."""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    system = (
        "You are a helpful personal productivity and financial coach. "
        "You help users improve their habits, manage expenses, and boost productivity. "
        "Be concise, friendly, and actionable."
    )
    messages = [{"role": "system", "content": system}]
    messages += st.session_state.chat_history
    messages.append({"role": "user", "content": user_message})

    reply = _call_api(messages, max_tokens=600)

    st.session_state.chat_history.append({"role": "user",      "content": user_message})
    st.session_state.chat_history.append({"role": "assistant", "content": reply})
    return reply


def generate_expense_analysis(expense_data: dict) -> str:
    """Analyse spending from a dict summary."""
    total   = expense_data.get("total", 0)
    cats    = expense_data.get("categories", {})
    budget  = expense_data.get("budget", 0)
    cat_str = ", ".join(f"{k}: ₹{v:.0f}" for k, v in cats.items()) if cats else "No data"

    prompt = (
        f"Analyse this user's monthly expenses and give 3-4 concrete tips:\n"
        f"- Total spent: ₹{total:.0f}\n"
        f"- Budget: ₹{budget:.0f}\n"
        f"- By category: {cat_str}\n"
        f"Keep it brief and actionable."
    )
    return get_ai_response(prompt)


def generate_productivity_analysis(task_data: dict) -> str:
    """Analyse task completion and give productivity tips."""
    completed = task_data.get("completed", 0)
    total     = task_data.get("total", 0)
    rate      = (completed / total * 100) if total else 0
    overdue   = task_data.get("overdue", 0)

    prompt = (
        f"Analyse this user's productivity and give 3-4 actionable suggestions:\n"
        f"- Tasks completed: {completed}/{total} ({rate:.0f}%)\n"
        f"- Overdue tasks: {overdue}\n"
        f"Be encouraging and specific."
    )
    return get_ai_response(prompt)


def generate_monthly_summary(user_stats: dict) -> str:
    """Generate a full monthly summary report text."""
    prompt = (
        "Generate a concise monthly life summary report (200 words) for this user:\n"
        f"{user_stats}\n"
        "Include: what went well, areas to improve, and one motivational closing line."
    )
    return get_ai_response(prompt, max_tokens=400)
