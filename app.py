import streamlit as st
import google.generativeai as genai
import os
import time
import re
from dotenv import load_dotenv

# -------------------------------------------------
# GEMINI SETUP
# -------------------------------------------------
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")

# -------------------------------------------------
# PAGE
# -------------------------------------------------
st.set_page_config(page_title="TalentScout Hiring Assistant")
st.title("🤖 TalentScout Hiring Assistant")
st.write("AI Powered Candidate Screening System")

# -------------------------------------------------
# SESSION STATE
# -------------------------------------------------
if "stage" not in st.session_state:
    st.session_state.stage = "start"

if "candidate" not in st.session_state:
    st.session_state.candidate = {}

if "answers" not in st.session_state:
    st.session_state.answers = []

EXIT_WORDS = ["exit", "quit", "bye", "stop"]

# -------------------------------------------------
# HELPERS
# -------------------------------------------------
def check_exit(text):
    if text and text.lower().strip() in EXIT_WORDS:
        st.warning("Interview ended.")
        st.stop()

# ---------- UNIQUE FAST QUESTION GENERATION ----------
def generate_questions(tech_stack):
    import re
    
    tech_list = [t.strip() for t in tech_stack.split(",") if t.strip()]
    all_questions = []

    for tech in tech_list:
        prompt = f"""
        Generate exactly 5 technical interview questions for {tech}.
        Number them 1 to 5.
        One question per line.
        """

        try:
            response = model.generate_content(prompt)
            text = response.text if response.text else ""

            # extract numbered lines safely
            matches = re.findall(r'\d+[\).\s-]*(.+)', text)

            cleaned = [m.strip() for m in matches if len(m.strip()) > 5]

            all_questions.extend(cleaned)

        except Exception as e:
            print("Gemini error:", e)

    # ---------- FALLBACK if Gemini fails ----------
    if not all_questions:
        for tech in tech_list:
            all_questions.extend([
                f"What is {tech} used for?",
                f"Explain core concepts of {tech}.",
                f"What are advantages of {tech}?",
                f"Describe a project using {tech}.",
                f"What challenges did you face using {tech}?"
            ])

    # remove duplicates
    return list(dict.fromkeys(all_questions))

# ---------- AI ANSWER EVALUATION ----------
def evaluate_answer(question, answer):
    prompt = f"""
    Interview Question: {question}
    Candidate Answer: {answer}

    Give:
    1. Short feedback
    2. Score out of 10
    """

    try:
        response = model.generate_content(prompt)
        return response.text
    except:
        return "Evaluation unavailable."

# -------------------------------------------------
# START
# -------------------------------------------------
if st.session_state.stage == "start":
    st.info("Welcome to TalentScout automated hiring system.")
    if st.button("Start Interview"):
        st.session_state.stage = "name"
        st.rerun()

# -------------------------------------------------
# NAME
# -------------------------------------------------
elif st.session_state.stage == "name":
    name = st.text_input("Full Name")
    if name:
        check_exit(name)
        st.session_state.candidate["name"] = name
        st.success(f"Welcome {name}!")
        st.session_state.stage = "email"
        st.rerun()

# -------------------------------------------------
# EMAIL VALIDATION
# -------------------------------------------------
elif st.session_state.stage == "email":
    email = st.text_input("Email Address")
    if email:
        if re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
            st.session_state.candidate["email"] = email
            st.session_state.stage = "phone"
            st.rerun()
        else:
            st.error("Enter valid email.")

# -------------------------------------------------
# PHONE VALIDATION
# -------------------------------------------------
elif st.session_state.stage == "phone":
    phone = st.text_input("Phone Number (10 digits)")
    if phone:
        if re.fullmatch(r"\d{10}", phone):
            st.session_state.candidate["phone"] = phone
            st.session_state.stage = "experience"
            st.rerun()
        else:
            st.error("Enter valid 10 digit phone number.")

# -------------------------------------------------
# EXPERIENCE
# -------------------------------------------------
elif st.session_state.stage == "experience":
    exp = st.number_input("Years of Experience", 0, 50)
    if st.button("Next"):
        st.session_state.candidate["experience"] = exp
        st.session_state.stage = "role"
        st.rerun()

# -------------------------------------------------
# ROLE
# -------------------------------------------------
elif st.session_state.stage == "role":
    role = st.text_input("Desired Role")
    if role:
        st.session_state.candidate["role"] = role
        st.session_state.stage = "location"
        st.rerun()

# -------------------------------------------------
# LOCATION
# -------------------------------------------------
elif st.session_state.stage == "location":
    loc = st.text_input("Current Location")
    if loc:
        st.session_state.candidate["location"] = loc
        st.session_state.stage = "tech"
        st.rerun()

# -------------------------------------------------
# TECH STACK
# -------------------------------------------------
elif st.session_state.stage == "tech":
    tech = st.text_area("Tech Stack (comma separated)")
    if tech:
        st.session_state.candidate["tech_stack"] = tech
        st.session_state.stage = "prepare"
        st.rerun()

elif st.session_state.stage == "prepare":

    st.subheader("Candidate Summary")
    st.json(st.session_state.candidate)

    if "question_list" not in st.session_state:
        with st.spinner("Generating interview questions..."):
            st.session_state.question_list = generate_questions(
                st.session_state.candidate["tech_stack"]
            )

            st.write("Generated Questions:", st.session_state.question_list)
            st.session_state.current_q = 0

    st.session_state.stage = "ask"
    st.rerun()

elif st.session_state.stage == "ask":
    # question asking logic
    st.subheader("Interview Questions")
    current_q = st.session_state.current_q
    if current_q < len(st.session_state.question_list):
        question = st.session_state.question_list[current_q]
        st.write(f"Question {current_q + 1}: {question}")
        answer = st.text_area("Your Answer:", key=f"answer_{current_q}")
        if answer:
            check_exit(answer)
            st.session_state.answers.append(answer)
            st.session_state.current_q += 1
            if st.session_state.current_q >= len(st.session_state.question_list):
                st.session_state.stage = "end"
            else:
                st.session_state.stage = "ask"

            st.rerun()
            if st.button("Next Question"):
                st.rerun()
elif st.session_state.stage == "end":

    st.balloons()
    st.success("Interview Completed!")
    st.success("Our team will contact you soon. Thank you for your time!")
