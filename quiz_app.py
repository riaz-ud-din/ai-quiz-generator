import json
import os
import streamlit as st
from groq import Groq

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Generate multiple-choice quizzes on any topic using Groq.")

# Sidebar configuration
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        help="Set GROQ_API_KEY in your environment or paste your key from console.groq.com.",
    )
    model = st.selectbox(
        "Model",
        options=[
            "openai/gpt-oss-120b",
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
        ],
        index=0,
        help="Check Groq Console for current free-tier rate limits and model availability.",
    )

topic = st.text_input("Quiz Topic", placeholder="e.g., SQL Joins, TCP/IP Networking, Photosynthesis")

col1, col2 = st.columns(2)
with col1:
    num_questions = st.slider("Number of Questions", min_value=2, max_value=10, value=5)
with col2:
    difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"], index=1)


def generate_quiz(client: Groq, model_name: str, quiz_topic: str, count: int, level: str) -> list[dict]:
    prompt = f"""Create a {count}-question multiple-choice quiz on "{quiz_topic}" at the "{level}" difficulty level.
Return ONLY valid JSON matching this exact structure (no markdown fences, no extra text):
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Brief explanation of why this option is correct."
    }}
  ]
}}
Rules:
- Each question must have exactly 4 options.
- "answer" must be an exact string match to one of the 4 items in "options".
"""

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "You are a precise quiz generator that outputs strictly valid JSON."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        response_format={"type": "json_object"},
    )

    raw_content = response.choices[0].message.content
    parsed = json.loads(raw_content)
    questions = parsed.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or malformed question list.")
    return questions


if st.button("Generate Quiz", type="primary"):
    if not api_key.strip():
        st.error("Please enter your Groq API key in the sidebar or set the GROQ_API_KEY environment variable.")
    elif not topic.strip():
        st.error("Please enter a quiz topic.")
    else:
        try:
            with st.spinner("Generating quiz..."):
                groq_client = Groq(api_key=api_key.strip())
                st.session_state.quiz_questions = generate_quiz(
                    groq_client, model, topic.strip(), num_questions, difficulty
                )
                st.session_state.submitted = False
        except Exception as exc:
            st.error(f"Failed to generate quiz: {exc}")

# Render quiz if generated
if "quiz_questions" in st.session_state and st.session_state.quiz_questions:
    st.divider()
    st.subheader("Answer the Questions")

    user_answers = {}
    for idx, item in enumerate(st.session_state.quiz_questions):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        choice = st.radio(
            f"**Q{idx + 1}. {q_text}**",
            options=options,
            key=f"q_{idx}",
            index=None,
        )
        user_answers[idx] = choice

    if st.button("Submit Answers"):
        st.session_state.submitted = True

    if st.session_state.get("submitted"):
        st.divider()
        score = 0
        total = len(st.session_state.quiz_questions)

        for idx, item in enumerate(st.session_state.quiz_questions):
            correct = item.get("answer")
            explanation = item.get("explanation", "")
            picked = user_answers.get(idx)

            if picked == correct:
                score += 1
                st.success(f"**Q{idx + 1}:** Correct! ({correct})")
            else:
                st.error(f"**Q{idx + 1}:** Your answer: `{picked or 'None'}` — Correct answer: **{correct}**")
            if explanation:
                st.caption(f"Explanation: {explanation}")

        st.info(f"**Final Score:** {score} / {total}")
