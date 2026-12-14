import json
import os

import streamlit as st
from groq import Groq

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")

# Free-tier models on Groq (check console.groq.com/docs/models for the current list)
MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]


def generate_quiz(client, model, topic, num_questions, difficulty):
    """Ask Groq for a multiple-choice quiz and return it as a list of dicts."""
    system_prompt = (
        "You are a quiz generator. Respond ONLY with valid JSON in this exact format:\n"
        '{"questions": [{"question": "...", "options": ["A", "B", "C", "D"], '
        '"answer_index": 0, "explanation": "..."}]}\n'
        "Each question must have exactly 4 options and exactly one correct answer. "
        "answer_index is the 0-based index of the correct option."
    )
    user_prompt = (
        f"Create {num_questions} multiple-choice questions about '{topic}' "
        f"at {difficulty} difficulty."
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
    )
    data = json.loads(response.choices[0].message.content)
    return data["questions"]


# ---------- Sidebar ----------
st.sidebar.header("Settings")
api_key = st.sidebar.text_input(
    "Groq API Key",
    value=os.getenv("GROQ_API_KEY", ""),
    type="password",
    help="Get a free key at https://console.groq.com/keys",
)
model = st.sidebar.selectbox("Model", MODELS)

# ---------- Main UI ----------
st.title("🧠 AI Quiz Generator")
st.caption("Enter a topic and let AI create a quiz for you.")

topic = st.text_input("Topic", placeholder="e.g. Python basics, World War II, Photosynthesis")
col1, col2 = st.columns(2)
num_questions = col1.slider("Number of questions", 3, 15, 5)
difficulty = col2.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

if "quiz" not in st.session_state:
    st.session_state.quiz = None
    st.session_state.quiz_id = 0
    st.session_state.submitted = False

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")
    elif not topic.strip():
        st.error("Please enter a topic.")
    else:
        try:
            with st.spinner("Generating your quiz..."):
                client = Groq(api_key=api_key)
                st.session_state.quiz = generate_quiz(
                    client, model, topic.strip(), num_questions, difficulty
                )
            st.session_state.quiz_id += 1
            st.session_state.submitted = False
        except Exception as e:
            st.error(f"Could not generate quiz: {e}")

# ---------- Quiz display ----------
quiz = st.session_state.quiz
if quiz:
    st.divider()
    with st.form("quiz_form"):
        answers = []
        for i, q in enumerate(quiz):
            st.subheader(f"Q{i + 1}. {q['question']}")
            choice = st.radio(
                "Choose one:",
                q["options"],
                index=None,
                key=f"q_{st.session_state.quiz_id}_{i}",
                label_visibility="collapsed",
            )
            answers.append(choice)
        submitted = st.form_submit_button("Submit Answers")

    if submitted:
        st.session_state.submitted = True

    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("Results")
        for i, q in enumerate(quiz):
            correct = q["options"][q["answer_index"]]
            user_answer = st.session_state.get(f"q_{st.session_state.quiz_id}_{i}")
            if user_answer == correct:
                score += 1
                st.success(f"Q{i + 1}: Correct! ✅  {correct}")
            else:
                st.error(
                    f"Q{i + 1}: Wrong ❌  Your answer: {user_answer or 'No answer'} | "
                    f"Correct: {correct}"
                )
            st.caption(f"💡 {q.get('explanation', '')}")
        st.metric("Your Score", f"{score} / {len(quiz)}")
