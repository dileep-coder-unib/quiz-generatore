
import json
import os
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="🧠",
    layout="centered"
)

st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq AI")

# ---------------------------------
# API KEY CONFIGURATION
# ---------------------------------

try:
    default_key = st.secrets.get(
        "GROQ_API_KEY",
        os.getenv("GROQ_API_KEY", "")
    )
except Exception:
    default_key = os.getenv("GROQ_API_KEY", "")

with st.sidebar:
    st.header("⚙️ Settings")

    api_key = st.text_input(
        "Groq API Key",
        value=default_key,
        type="password",
        help="Get your API key from console.groq.com"
    )

    model_choice = st.selectbox(
        "AI Model",
        [
            "llama-3.1-8b-instant",
            "openai/gpt-oss-20b",
            "openai/gpt-oss-120b"
        ]
    )

    num_questions = st.slider(
        "Number of Questions",
        3, 15, 5
    )

    difficulty = st.selectbox(
        "Difficulty",
        ["Easy", "Medium", "Hard"]
    )

# ---------------------------------
# SESSION STATE
# ---------------------------------

if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = []

if "submitted" not in st.session_state:
    st.session_state.submitted = False

# ---------------------------------
# QUIZ GENERATION FUNCTION
# ---------------------------------

def generate_quiz(topic, count, level, model, key):

    client = Groq(api_key=key)

    system_prompt = """
    You are an expert educational quiz generator.

    Generate questions in valid JSON format only.

    Required JSON structure:

    {
        "questions": [
            {
                "question": "Question text",
                "options": [
                    "Option A",
                    "Option B",
                    "Option C",
                    "Option D"
                ],
                "answer": "Correct option",
                "explanation": "Explanation of the correct answer"
            }
        ]
    }

    Rules:
    1. Generate exactly the requested number of questions.
    2. Every question must have exactly four options.
    3. Only one correct answer per question.
    4. Answer must exactly match one option.
    5. Include a short explanation.
    6. Return JSON only.
    """

    user_prompt = f"""
    Create exactly {count} multiple-choice questions.

    Topic: {topic}
    Difficulty: {level}

    Return the required JSON structure.
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.5,
        max_completion_tokens=6000
    )

    content = response.choices[0].message.content

    parsed = json.loads(content)

    questions = parsed.get("questions", [])

    if not isinstance(questions, list):
        raise ValueError("Invalid questions format.")

    if len(questions) != count:
        raise ValueError(
            f"Expected {count} questions, received {len(questions)}."
        )

    for q in questions:

        if not isinstance(q, dict):
            raise ValueError("Invalid question format.")

        required = [
            "question",
            "options",
            "answer",
            "explanation"
        ]

        for field in required:
            if field not in q:
                raise ValueError(f"Missing field: {field}")

        if not isinstance(q["options"], list):
            raise ValueError("Options must be a list.")

        if len(q["options"]) != 4:
            raise ValueError("Each question needs four options.")

        if len(set(q["options"])) != 4:
            raise ValueError("Options must be unique.")

        if q["answer"] not in q["options"]:
            raise ValueError("Correct answer does not match options.")

    return questions


# ---------------------------------
# USER INPUT
# ---------------------------------

topic = st.text_area(
    "Enter a topic or paste your study notes:",
    placeholder="Example: Python Programming, Networking, Artificial Intelligence...",
    height=120
)

# ---------------------------------
# GENERATE QUIZ
# ---------------------------------

if st.button(
    "🚀 Generate Quiz",
    type="primary",
    use_container_width=True
):

    if not api_key.strip():
        st.error("Please enter your Groq API key.")

    elif not topic.strip():
        st.warning("Please enter a topic.")

    else:

        with st.spinner("AI is generating your quiz..."):

            try:

                questions = generate_quiz(
                    topic=topic.strip(),
                    count=num_questions,
                    level=difficulty,
                    model=model_choice,
                    key=api_key.strip()
                )

                st.session_state.quiz_data = questions
                st.session_state.submitted = False

                # Clear previous answers
                for i in range(15):
                    st.session_state.pop(f"q_{i}", None)

                st.success("Quiz generated successfully!")

            except Exception as e:

                st.error(f"Quiz generation failed: {str(e)}")


# ---------------------------------
# DISPLAY QUIZ
# ---------------------------------

if st.session_state.quiz_data:

    st.divider()

    st.subheader("📝 Your Quiz")

    questions = st.session_state.quiz_data

    with st.form("quiz_form"):

        user_answers = {}

        for idx, q in enumerate(questions):

            st.markdown(
                f"### Question {idx + 1}"
            )

            st.write(q["question"])

            user_answers[idx] = st.radio(
                f"Choose your answer for Q{idx + 1}",
                options=q["options"],
                key=f"q_{idx}",
                index=None
            )

            st.write("")

        submitted = st.form_submit_button(
            "Submit Answers",
            type="primary",
            use_container_width=True
        )

        if submitted:

            st.session_state.submitted = True

# ---------------------------------
# RESULTS
# ---------------------------------

if st.session_state.submitted:

    st.divider()

    st.header("📊 Quiz Results")

    questions = st.session_state.quiz_data

    score = 0

    for idx, q in enumerate(questions):

        selected = st.session_state.get(f"q_{idx}")

        correct = q["answer"]

        if selected == correct:

            score += 1

            st.success(
                f"Question {idx + 1}: Correct!"
            )

        else:

            st.error(
                f"Question {idx + 1}: Incorrect"
            )

            st.write(
                f"Your answer: {selected or 'Not answered'}"
            )

            st.write(
                f"Correct answer: {correct}"
            )

        st.info(
            f"Explanation: {q['explanation']}"
        )

    total = len(questions)

    percentage = round((score / total) * 100)

    st.divider()

    st.subheader("🏆 Final Score")

    st.metric(
        "Your Result",
        f"{score}/{total}",
        f"{percentage}%"
    )

    if percentage >= 80:
        st.balloons()
        st.success("Excellent performance!")

    elif percentage >= 50:
        st.success("Good effort! Keep practicing.")

    else:
        st.warning("Keep learning and try again!")

    if st.button("🔄 Generate New Quiz"):

        st.session_state.quiz_data = []
        st.session_state.submitted = False

        for i in range(15):
            st.session_state.pop(f"q_{i}", None)

        st.rerun()
