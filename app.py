
import streamlit as st
from openai import OpenAI

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="HR Interviewer",
    page_icon="💬"
)

st.title("HR Interviewer")


# ==========================================
# 2. SESSION STATE INITIALIZATION
# ==========================================

defaults = {
    "setup_complete": False,
    "user_message_count": 0,
    "feedback_shown": False,
    "chat_complete": False,
    "messages": [],
    "name": "",
    "experience": "",
    "skills": "",
    "level": "Junior",
    "position": "Data Scientist",
    "company": "Amazon",
    "openai_model": "openai/gpt-oss-120b"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# 3. AVAILABLE OPTIONS
# ==========================================

positions = (
    "Data Scientist",
    "Gen AI",
    "Data Engineer",
    "ML Engineer",
    "BI Analyst",
    "Financial Analyst"
)

levels = (
    "Junior",
    "Mid-level",
    "Senior"
)

companies = (
    "Amazon",
    "Meta",
    "Udemy",
    "365 Company",
    "Nestle",
    "LinkedIn",
    "Spotify"
)


# ==========================================
# 4. VALIDATE SESSION STATE
# ==========================================

if st.session_state["position"] not in positions:
    st.session_state["position"] = "Data Scientist"

if st.session_state["level"] not in levels:
    st.session_state["level"] = "Junior"

if st.session_state["company"] not in companies:
    st.session_state["company"] = "Amazon"


# ==========================================
# 5. HELPER FUNCTIONS
# ==========================================

def complete_setup():
    st.session_state.setup_complete = True


def show_feedback():
    st.session_state.feedback_shown = True


def restart_interview():
    # Reset all application and widget states
    keys_to_reset = [
        "setup_complete",
        "user_message_count",
        "feedback_shown",
        "chat_complete",
        "messages",
        "name",
        "experience",
        "skills",
        "level",
        "position",
        "company",
        "openai_model"
    ]

    for key in keys_to_reset:
        if key in st.session_state:
            del st.session_state[key]


# ==========================================
# 6. PERSONAL INFORMATION / SETUP
# ==========================================

if not st.session_state.setup_complete:

    st.subheader("Personal Information")

    st.text_input(
        "Name",
        placeholder="Enter your name",
        max_chars=40,
        key="name"
    )

    st.text_area(
        "Experience",
        placeholder="Describe your experience",
        max_chars=200,
        key="experience"
    )

    st.text_area(
        "Skills",
        placeholder="List your skills",
        max_chars=200,
        key="skills"
    )

    # Company and Position
    st.subheader("Company and Position")

    col1, col2 = st.columns(2)

    with col1:
        st.radio(
            "Choose level",
            options=levels,
            key="level"
        )

    with col2:
        st.selectbox(
            "Choose a position",
            options=positions,
            key="position"
        )

    st.selectbox(
        "Select a Company",
        options=companies,
        key="company"
    )

    # Start Interview
    st.button(
        "Start Interview",
        on_click=complete_setup,
        type="primary"
    )


# ==========================================
# 7. INTERVIEW PHASE
# ==========================================

if (
    st.session_state.setup_complete
    and not st.session_state.feedback_shown
    and not st.session_state.chat_complete
):

    st.info(
        "Start by introducing yourself.",
        icon="👋"
    )

    # Initialize Groq client
    client = OpenAI(
        api_key=st.secrets["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1"
    )

    # Initialize system prompt
    if not st.session_state.messages:

        st.session_state.messages = [
            {
                "role": "system",
                "content": f"""
                You are an experienced HR executive.

                You are interviewing a candidate with the following details:

                Name: {st.session_state['name']}
                Experience: {st.session_state['experience']}
                Skills: {st.session_state['skills']}
                Level: {st.session_state['level']}
                Position: {st.session_state['position']}
                Company: {st.session_state['company']}

                Interview Instructions:

                1. Start by asking the candidate to introduce themselves.
                2. After their introduction, ask exactly 3 interview
                   questions relevant to their position and experience.
                3. Ask only ONE question at a time.
                4. Wait for the candidate's answer before asking
                   the next question.
                5. Do not reveal the correct answers.
                6. Do not answer questions unrelated to the interview.
                7. After the third interview question is answered,
                   thank the candidate and end the interview.
                8. Keep your language professional and friendly.
                """
            },
            {
                "role": "assistant",
                "content": "Welcome to your interview! Please start by introducing yourself."
            }
        ]

    # Display conversation history
    for message in st.session_state.messages:

        if message["role"] != "system":

            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    # ======================================
    # 8. HANDLE USER INPUT
    # ======================================

    # 1 introduction + 3 interview answers = 4 messages

    if st.session_state.user_message_count < 4:

        prompt = st.chat_input(
            "Your response",
            max_chars=1000
        )

        if prompt:

            # Save user message
            st.session_state.messages.append(
                {
                    "role": "user",
                    "content": prompt
                }
            )

            st.session_state.user_message_count += 1

            with st.chat_message("user"):
                st.markdown(prompt)

            # Generate assistant response for introduction
            # and first two interview answers.

            if st.session_state.user_message_count <= 3:

                try:

                    with st.chat_message("assistant"):

                        stream = client.chat.completions.create(
                            model=st.session_state["openai_model"],
                            messages=[
                                {
                                    "role": message["role"],
                                    "content": message["content"]
                                }
                                for message in st.session_state.messages
                            ],
                            stream=True
                        )

                        response = st.write_stream(stream)

                    # Save assistant response
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": response
                        }
                    )

                except Exception as e:
                    st.error(f"Interview API Error: {e}")

            # After 3 interview answers, complete interview
            if st.session_state.user_message_count >= 4:
                st.session_state.chat_complete = True
                st.rerun()


# ==========================================
# 9. INTERVIEW COMPLETION
# ==========================================

if (
    st.session_state.chat_complete
    and not st.session_state.feedback_shown
):

    st.success("Interview completed successfully!")

    st.button(
        "Get Feedback",
        on_click=show_feedback,
        type="primary"
    )


# ==========================================
# 10. FEEDBACK GENERATION
# ==========================================

if st.session_state.feedback_shown:

    st.subheader("Interview Feedback")

    # Prepare conversation history
    conversation_history = "\n".join(
        [
            f"{msg['role']}: {msg['content']}"
            for msg in st.session_state.messages
            if msg["role"] != "system"
        ]
    )

    # Initialize feedback client
    feedback_client = OpenAI(
        api_key=st.secrets["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1"
    )

    try:

        with st.spinner("Generating your interview feedback..."):

            feedback_completion = feedback_client.chat.completions.create(
                model="qwen/qwen3.8-27b",
                messages=[
                    {
                        "role": "system",
                        "content": """
                        You are an expert technical interview evaluator.

                        Evaluate the candidate's interview performance.

                        Follow this exact format:

                        Overall Score: X/10

                        Feedback:
                        - Overall Performance:
                        - Technical Knowledge:
                        - Strengths:
                        - Weaknesses:
                        - Areas for Improvement:

                        Instructions:
                        - Evaluate only the candidate's answers.
                        - Be specific and objective.
                        - Avoid repeating the interview questions.
                        - Keep feedback concise but meaningful.
                        - Do not ask questions.
                        - Do not engage in conversation.
                        """
                    },
                    {
                        "role": "user",
                        "content": f"Evaluate this interview:\n{conversation_history}"
                    }
                ]
            )

        # Display feedback
        feedback = feedback_completion.choices[0].message.content

        st.markdown(feedback)

    except Exception as e:
        st.error(f"Feedback API Error: {e}")

    # Restart button
    st.button(
        "Restart Interview",
        on_click=restart_interview,
        type="primary"
    )
