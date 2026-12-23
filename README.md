# AI-Powered English Placement Test

An adaptive English placement application built with Python, Streamlit, LangChain, LangGraph, and MySQL. It estimates a learner's CEFR level (A1–C2) through five written tasks.

## Features

- Adaptive difficulty starting at B1
- Two AI examiner passes with structured scoring
- Writing, grammar, vocabulary, and reading assessment
- Automatic exam saving and resuming with MySQL
- CEFR estimate, feedback, corrections, and a 7-day study plan
- PDF and JSON report exports

## Tech Stack

Python 3.10+ · Streamlit · LangChain · LangGraph · Groq API · Pydantic · MySQL · ReportLab

## Getting Started

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   pip install reportlab
   ```

2. Run `schema.sql` on your MySQL server.
3. Create a `.env` file in the project directory:

   ```env
   GROQ_API_KEY=your_api_key
   MODEL=openai/gpt-oss-20b
   DB_HOST=127.0.0.1
   DB_PORT=3307
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=english_agent
   ```

4. Launch the application:

   ```bash
   streamlit run app.py
   ```

## Project Structure

```text
app.py            # Streamlit interface and reports
engine.py         # AI assessment workflow
policy.py         # CEFR rules and question bank
db.py             # Database operations
schema.sql        # MySQL schema
requirements.txt  # Python dependencies
```
