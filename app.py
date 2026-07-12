import streamlit as st
import google.generativeai as genai
import json
import random

# --- Page Config ---
st.set_page_config(page_title="ELS Assistant", page_icon="🎓", layout="wide")

# --- Custom CSS for clean UI ---
st.markdown("""
    <style>
    .stTextArea textarea {
        font-size: 16px !important;
    }
    .stTextInput input {
        font-size: 16px !important;
    }
    </style>
""", unsafe_allow_html=True)

if "api_notified" not in st.session_state:
    st.session_state.api_notified = False

# --- Sidebar: API Key and Navigation ---
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except (KeyError, FileNotFoundError):
    api_key = None

with st.sidebar:
    st.title("🎓 ELS Assistant Settings")
    
    if not api_key:
        st.markdown("Please enter your Google Gemini API key to proceed. [Get a free API key here](https://aistudio.google.com/app/apikey)")
        api_key = st.text_input("Gemini API Key", type="password", placeholder="AIzaSy...")
    else:
        if not st.session_state.api_notified:
            st.toast("API Key successfully loaded securely!", icon="✅")
            st.session_state.api_notified = True
    
    if api_key:
        try:
            genai.configure(api_key=api_key)
        except Exception as e:
            st.toast(f"Error configuring API key: {e}", icon="❌")
            
    st.divider()
    st.title("🧭 Navigation")
    page = st.radio("Go to", ["Home", "Writing Grader", "Reading Practice", "SSP Practice"])

# --- Helper Function for Gemini ---
def get_gemini_response(prompt, json_mode=False):
    if not api_key:
        st.error("Please enter your Google Gemini API Key in the sidebar.")
        return None
    try:
        available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        available_models.sort(key=lambda x: ('flash' in x, x), reverse=True)
        
        last_error = None
        # Use JSON mode explicitly if needed
        generation_config = {"response_mime_type": "application/json"} if json_mode else None
        
        for model_name in available_models:
            try:
                clean_name = model_name.replace('models/', '')
                model = genai.GenerativeModel(clean_name, generation_config=generation_config)
                response = model.generate_content(prompt)
                return response.text
            except Exception as e:
                last_error = e
                continue 
                
        if last_error:
            st.error(f"Error communicating with LLM after trying all available models: {last_error}")
        return None
        
    except Exception as e:
        st.error(f"Error initializing API: {e}")
        return None

# --- Page 0: Home ---
if page == "Home":
    st.title("Welcome to the 107 ELS Assistant 🎓")
    st.markdown("""
    This intelligent application is designed to help you practice and perfect your English language skills, specifically tailored to your 107 syllabus!
    
    👈 **Use the sidebar menu to navigate between different practice areas:**
    
    * **📝 Writing Grader:** Submit your Problem/Solution essays (or even just partial paragraphs) for instant, detailed grading on your structure and grammar.
    * **📖 Reading Practice:** Generate entirely unique, dynamic reading comprehension tests on random topics with a mix of True/False, Multiple Choice, and Fill-in-the-blank questions.
    * **🎯 SSP Practice:** Take targeted quizzes specifically testing 107 grammar rules like infinitive of purpose, negative prefixes/suffixes, active/passive voice, and past simple vs. present perfect.
    
    **Select a practice area from the left to get started!**
    """)

# --- Page 1: Writing Grader ---
elif page == "Writing Grader":
    st.header("📝 Writing Grader")
    st.subheader("Problem/Solution Essay")
    
    st.info("""
    **Required Essay Structure:**
    1. **Introduction:** Hook, Background (Past and Present), Thesis Statement.
    2. **Body Paragraph 1:** Topic sentence, Addressing the Problem(s).
    3. **Body Paragraph 2:** Topic sentence, Addressing the Solution(s).
    4. **Conclusion:** Summary and final thought.
    
    *Note: You can submit partial essays (e.g., just the introduction) and the AI will only grade the parts you submit.*
    """)
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        essay_text = st.text_area("Paste your essay here:", height=400, placeholder="Write your essay here...")
        grade_btn = st.button("Grade My Writing", type="primary", use_container_width=True)
    
    if grade_btn:
        if not api_key:
            with col2:
                st.error("Please provide your API key in the sidebar before grading.")
        elif not essay_text.strip():
            with col1:
                st.warning("Please enter some text to grade.")
        else:
            with col2:
                with st.spinner("Analyzing your writing..."):
                    grading_prompt = f"""
You are an expert English language teacher grading a Problem/Solution essay.

The strict required structure for the full essay is:
1. Introduction: Hook, Background (Past and Present), Thesis Statement.
2. Body Paragraph 1: Topic sentence, Addressing the Problem(s).
3. Body Paragraph 2: Topic sentence, Addressing the Solution(s).
4. Conclusion: Summary and final thought.

CRUCIAL RULE FOR PARTIAL SUBMISSIONS: 
Analyze the submitted text to see which parts of the required structure they actually wrote (e.g., maybe they ONLY wrote an Introduction, or just an Intro and Body 1).
You MUST grade ONLY what they have written. Treat whatever they submitted as the entire assignment. Grade it out of 100 points based entirely on the quality of the sections they provided. Do NOT deduct points for missing paragraphs (like Body 2 or Conclusion) if they didn't write them yet.

IMPORTANT: At the very top of your response, output an overall score exactly in this format:
SCORE: X/100
(where X is the number of points)

Feedback Format: After the score, provide a structured breakdown of what they got right, point out grammatical or structural mistakes, and provide specific options for correction. Use Markdown for a clean output. Keep the tone encouraging but professional.

Student's Submission:
\"\"\"{essay_text}\"\"\"
"""
                    feedback = get_gemini_response(grading_prompt)
                    if feedback:
                        # Extract SCORE dynamically and style it
                        score_match = None
                        feedback_lines = feedback.split('\n')
                        for line in feedback_lines:
                            if line.strip().upper().startswith('SCORE:'):
                                score_match = line.strip()
                                break
                        
                        if score_match:
                            try:
                                score_val_str = score_match.upper().replace('SCORE:', '').split('/')[0].strip()
                                score_val = float(score_val_str)
                                if score_val >= 80:
                                    color = "#28a745" # Green
                                elif score_val >= 60:
                                    color = "#fd7e14" # Orange
                                else:
                                    color = "#dc3545" # Red
                                
                                st.markdown(f"<h2 style='color: {color}; font-weight: bold;'>Overall Score: {score_val_str} / 100</h2>", unsafe_allow_html=True)
                                # Remove the SCORE line from the feedback body to render cleanly
                                feedback = feedback.replace(score_match, '')
                            except:
                                pass
                        
                        st.markdown("### 📊 Detailed Feedback")
                        st.markdown(feedback)

# --- Page 2: Reading Practice ---
elif page == "Reading Practice":
    st.header("📖 Reading Practice Test")
    st.markdown("Test your reading comprehension with AI-generated passages and varied question types.")
    
    if "reading_data" not in st.session_state:
        st.session_state.reading_data = None
        
    num_questions = st.slider("Select number of questions:", min_value=10, max_value=30, value=10, step=1)
    
    if st.button("Generate New Reading Test", type="primary"):
        if not api_key:
            st.error("Please provide your API key in the sidebar.")
        else:
            with st.spinner(f"Generating reading passage and {num_questions} questions..."):
                topics = [
                    "History & Archeology", "Science & Nature", "Technology & Future", 
                    "Arts & Culture", "Psychology & Sociology", "Business & Economics", 
                    "Health & Medicine", "Environment & Climate", "Space Exploration", 
                    "Literature & Philosophy", "Modern Architecture", "Oceanography"
                ]
                selected_topic = random.choice(topics)
                
                mcq_count = round(num_questions * (2/3))
                remaining = num_questions - mcq_count
                tfng_count = remaining // 2
                fitb_count = remaining - tfng_count
                
                generation_prompt = f"""
Generate a B2/C1 level English reading passage (approximately 500-700 words).
The general theme of this passage must be: {selected_topic}. Please pick a highly specific, unique, and interesting sub-topic within this theme to ensure every generated test is completely different.

CRUCIAL: You MUST explicitly label each paragraph with a letter (e.g., [Paragraph A], [Paragraph B], [Paragraph C]) at the start of the paragraph.

Then, provide EXACTLY {num_questions} questions based on the passage. For your questions, you may refer to specific paragraphs by their letter (e.g., "In Paragraph B, what does...").

You must organize the questions into three grouped sections in this exact order. You MUST generate the exact counts specified:
1. Exactly {tfng_count} True / False / Not Given questions (type: "tfng")
2. Exactly {mcq_count} Multiple Choice questions (Inferring, main idea, or vocab) with 4 options (type: "mcq")
3. Exactly {fitb_count} Fill in the blank questions (A sentence related to the passage with a blank to fill in) (type: "fitb")

Ensure all questions of the same type are grouped together in the JSON array (all 'tfng' first, then all 'mcq', then all 'fitb').

You MUST output ONLY a valid JSON object. Do not include markdown formatting or backticks around the json. The JSON schema must be EXACTLY:
""" + """{
    "title": "A catchy title for the passage",
    "passage": "the text of the passage",
    "questions": [
        {
            "id": 1,
            "type": "tfng",
            "question": "statement here",
            "options": ["True", "False", "Not Given"],
            "correct_answer": "True"
        },
        {
            "id": 2,
            "type": "mcq",
            "question": "question here",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct_answer": "Option A"
        },
        {
            "id": 3,
            "type": "fitb",
            "question": "sentence with _____ here",
            "correct_answer": "word"
        }
    ]
}
"""
                # Use JSON mode for reliable parsing
                response_text = get_gemini_response(generation_prompt, json_mode=True)
                if response_text:
                    try:
                        # Clean potential markdown if the model ignored instructions
                        clean_text = response_text.strip()
                        
                        start_idx = clean_text.find('{')
                        end_idx = clean_text.rfind('}')
                        if start_idx != -1 and end_idx != -1:
                            clean_text = clean_text[start_idx:end_idx+1]
                            
                        data = json.loads(clean_text)
                        st.session_state.reading_data = data
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to parse the generated test. Please try again. Error: {e}")

    # Display the Practice Area if data exists
    if st.session_state.reading_data:
        st.divider()
        passage_title = st.session_state.reading_data.get("title", "Reading Passage")
        st.markdown(f"### 📄 {passage_title}")
        
        st.info(st.session_state.reading_data["passage"])
        
        st.markdown("### ❓ Comprehension Questions")
        
        with st.form("reading_test_form"):
            user_answers = {}
            current_group = None
            for i, q in enumerate(st.session_state.reading_data["questions"]):
                # Force sequential numbering in case AI messes up the IDs
                q['id'] = i + 1 
                
                if q["type"] != current_group:
                    current_group = q["type"]
                    if current_group == "tfng":
                        st.subheader("Section 1: True / False / Not Given")
                    elif current_group == "mcq":
                        st.subheader("Section 2: Multiple Choice")
                    elif current_group == "fitb":
                        st.subheader("Section 3: Fill in the Blank")
                
                st.markdown(f"**{q['id']}. {q['question']}**")
                
                if q["type"] == "tfng":
                    user_answers[q['id']] = st.radio("Select answer:", q.get("options", ["True", "False", "Not Given"]), key=f"q_{q['id']}", index=None)
                elif q["type"] == "mcq":
                    user_answers[q['id']] = st.radio("Select choice:", q.get("options", ["A", "B", "C", "D"]), key=f"q_{q['id']}", index=None)
                elif q["type"] == "fitb":
                    user_answers[q['id']] = st.text_input("Fill in the blank:", key=f"q_{q['id']}")
                    
                st.markdown("---")
                
            submit_answers = st.form_submit_button("Submit Answers")
            
        if submit_answers:
            if not api_key:
                st.error("Please enter your API Key in the sidebar.")
            else:
                missing = [k for k, v in user_answers.items() if not v or not str(v).strip()]
                if missing:
                    st.warning("Please answer all questions before submitting.")
                else:
                    with st.spinner("Grading your answers..."):
                        # Build prompt for LLM grading to handle flexible grading (like synonyms for fill in the blank)
                        grading_prompt = f"""
You are an expert English teacher grading a student's reading comprehension test.
Passage: {st.session_state.reading_data["passage"]}

"""
                        for q in st.session_state.reading_data["questions"]:
                            grading_prompt += f"\nQuestion {q['id']}: {q['question']}\nCorrect Answer: {q.get('correct_answer', 'N/A')}\nStudent's Answer: {user_answers[q['id']]}\n"

                        grading_prompt += """
Please grade the student's answers.
For each question, indicate if they got it correct and why.
For 'Fill in the blank', accept synonyms or slight variations if they make contextual sense.
IMPORTANT: At the very top of your response, provide the total score strictly in this format:
SCORE: X/{len(st.session_state.reading_data["questions"])}
(where X is the number of correct answers)

Use Markdown for clean formatting.
"""
                        feedback = get_gemini_response(grading_prompt)
                        if feedback:
                            # Extract SCORE dynamically and style it
                            score_match = None
                            feedback_lines = feedback.split('\n')
                            for line in feedback_lines:
                                if line.strip().upper().startswith('SCORE:'):
                                    score_match = line.strip()
                                    break
                            
                            if score_match:
                                try:
                                    score_val_str = score_match.upper().replace('SCORE:', '').split('/')[0].strip()
                                    score_val = float(score_val_str)
                                    total_q = len(st.session_state.reading_data["questions"])
                                    if score_val == total_q:
                                        color = "#28a745" # Green
                                    elif score_val >= (total_q * 0.5):
                                        color = "#fd7e14" # Orange
                                    else:
                                        color = "#dc3545" # Red
                                    
                                    st.success("Test graded successfully!")
                                    st.markdown(f"<h2 style='color: {color}; font-weight: bold;'>Total Score: {score_val_str} / {total_q}</h2>", unsafe_allow_html=True)
                                    feedback = feedback.replace(score_match, '')
                                except:
                                    pass
                                    
                            st.markdown("### 📝 Detailed Grading Feedback")
                            st.markdown(feedback)

# --- Page 3: SSP Practice ---
elif page == "SSP Practice":
    st.header("🎯 SSP Grammar & Vocabulary Practice")
    st.markdown("Test your knowledge on key 107 grammar topics: Infinitive of purpose, negative prefixes/suffixes, active/passive voice, and past simple vs present perfect.")
    
    if "ssp_data" not in st.session_state:
        st.session_state.ssp_data = None
        
    num_questions = st.slider("Select number of questions:", min_value=10, max_value=30, value=10, step=1)
    
    if st.button("Generate SSP Test", type="primary"):
        if not api_key:
            st.error("Please provide your API key in the sidebar.")
        else:
            with st.spinner(f"Generating {num_questions} SSP questions..."):
                generation_prompt = f"""
You are an expert English teacher creating a Grammar and Vocabulary practice test for a B2 level student.
Generate EXACTLY {num_questions} multiple-choice questions.

CRUCIAL RULE: You must ONLY test the following specific grammar and vocabulary topics:
1. Infinitive of purpose
2. Negative prefixes and suffixes (e.g., un-, in-, dis-, -less, etc.)
3. Active and passive voice
4. Past simple vs Present perfect

Distribute the {num_questions} questions evenly across these four topics.

You MUST output ONLY a valid JSON object. Do not include markdown formatting or backticks around the json. The JSON schema must be EXACTLY:
""" + """{
    "questions": [
        {
            "id": 1,
            "topic": "Active and passive voice",
            "question": "Fill in the blank with the correct form...",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct_answer": "Option A"
        }
    ]
}
"""
                response_text = get_gemini_response(generation_prompt, json_mode=True)
                if response_text:
                    try:
                        clean_text = response_text.strip()
                        
                        start_idx = clean_text.find('{')
                        end_idx = clean_text.rfind('}')
                        if start_idx != -1 and end_idx != -1:
                            clean_text = clean_text[start_idx:end_idx+1]
                            
                        data = json.loads(clean_text)
                        st.session_state.ssp_data = data
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to parse the generated test. Please try again. Error: {e}")

    # Display the SSP Practice Area if data exists
    if st.session_state.ssp_data:
        st.divider()
        st.markdown("### ❓ SSP Questions")
        
        with st.form("ssp_test_form"):
            user_answers = {}
            for i, q in enumerate(st.session_state.ssp_data["questions"]):
                q['id'] = i + 1 
                st.markdown(f"**{q['id']}. {q['question']}**")
                user_answers[q['id']] = st.radio("Select choice:", q.get("options", ["A", "B", "C", "D"]), key=f"ssp_q_{q['id']}", index=None)
                st.markdown("---")
                
            submit_answers = st.form_submit_button("Submit Answers")
            
        if submit_answers:
            if not api_key:
                st.error("Please enter your API Key in the sidebar.")
            else:
                missing = [k for k, v in user_answers.items() if not v or not str(v).strip()]
                if missing:
                    st.warning("Please answer all questions before submitting.")
                else:
                    with st.spinner("Grading your answers..."):
                        grading_prompt = f"""
You are an expert English teacher grading a student's SSP Grammar and Vocabulary test.

"""
                        for q in st.session_state.ssp_data["questions"]:
                            grading_prompt += f"\nQuestion {q['id']}: {q['question']}\nTopic: {q.get('topic', 'N/A')}\nCorrect Answer: {q.get('correct_answer', 'N/A')}\nStudent's Answer: {user_answers[q['id']]}\n"

                        grading_prompt += """
Please grade the student's answers.
For each question, indicate if they got it correct and briefly explain the grammar rule behind the correct answer so they can learn.

IMPORTANT: At the very top of your response, provide the total score strictly in this format:
SCORE: X/Y
(where X is the number of correct answers, and Y is the total number of questions)

Use Markdown for clean formatting.
"""
                        feedback = get_gemini_response(grading_prompt)
                        if feedback:
                            score_match = None
                            feedback_lines = feedback.split('\n')
                            for line in feedback_lines:
                                if line.strip().upper().startswith('SCORE:'):
                                    score_match = line.strip()
                                    break
                            
                            if score_match:
                                try:
                                    score_val_str = score_match.upper().replace('SCORE:', '').split('/')[0].strip()
                                    score_val = float(score_val_str)
                                    total_q = len(st.session_state.ssp_data["questions"])
                                    if score_val == total_q:
                                        color = "#28a745" # Green
                                    elif score_val >= (total_q * 0.5):
                                        color = "#fd7e14" # Orange
                                    else:
                                        color = "#dc3545" # Red
                                    
                                    st.success("SSP Test graded successfully!")
                                    st.markdown(f"<h2 style='color: {color}; font-weight: bold;'>Total Score: {score_val_str} / {total_q}</h2>", unsafe_allow_html=True)
                                    feedback = feedback.replace(score_match, '')
                                except:
                                    pass
                                    
                            st.markdown("### 📝 Detailed Grading Feedback")
                            st.markdown(feedback)
