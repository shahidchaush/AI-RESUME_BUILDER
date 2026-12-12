import os
import uuid
import time
import logging
from io import BytesIO

from flask import Flask, render_template, request, session
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader
from dotenv import load_dotenv
from google import genai
from google.genai import types


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "change-this-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# KEEPING YOUR EXISTING MODEL
GEMINI_MODEL = "gemini-3.5-flash-lite"

MAX_RESUME_CHARS = 10000


# --------------------------------------------------
# GEMINI AI CAREER ASSISTANT
# --------------------------------------------------

def get_career_response(message, previous_messages=None):

    if not GEMINI_API_KEY:
        return "AI service is not configured. Please check your API key."

    contents = []

    for item in (previous_messages or [])[-10:]:

        role = "user" if item["sender"] == "user" else "model"

        contents.append({
            "role": role,
            "parts": [{"text": item["text"]}]
        })

    contents.append({
        "role": "user",
        "parts": [{"text": message}]
    })

    for attempt in range(3):

        client = None

        try:

            logging.info(
                "Gemini request attempt %s using %s",
                attempt + 1,
                GEMINI_MODEL
            )

            client = genai.Client(
                api_key=GEMINI_API_KEY
            )

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction="""
                    You are AI Career Assistant, a professional,
                    friendly and knowledgeable career mentor.

                    Your responsibilities include:

                    1. Resume and CV improvement.
                    2. ATS resume optimization.
                    3. Interview preparation.
                    4. Job application guidance.
                    5. Programming and technical skills.
                    6. Career planning and roadmaps.
                    7. Internship and placement preparation.
                    8. College projects and portfolio development.

                    Give practical, detailed and useful answers.
                    Avoid repeating previous answers.
                    Understand conversation context.
                    Use numbered steps for instructions.
                    Never invent qualifications or job openings.
                    """,
                    temperature=0.8,
                    max_output_tokens=800
                )
            )

            answer = response.text or ""

            if answer.strip():

                logging.info("Gemini response generated successfully")

                return answer.strip()

            return "The AI could not generate a response. Please try again."

        except Exception as e:

            error_message = str(e).lower()

            temporary_error = any(term in error_message for term in [
                "503",
                "unavailable",
                "429",
                "resource_exhausted",
                "500",
                "internal server error",
                "high demand",
                "overloaded",
                "timeout"
            ])

            logging.exception(
                "Gemini attempt %s failed",
                attempt + 1
            )

            if temporary_error and attempt < 2:

                wait_time = 2 ** (attempt + 1)

                logging.info(
                    "Temporary Gemini error. Retrying in %s seconds.",
                    wait_time
                )

                time.sleep(wait_time)

                continue

            return (
                "Gemini AI is temporarily unavailable. "
                "Please try again shortly."
            )

        finally:

            if client:

                try:
                    client.close()
                except Exception:
                    pass

    return "Gemini AI is temporarily unavailable. Please try again."


# --------------------------------------------------
# COMMON PDF TEXT EXTRACTION
# --------------------------------------------------

def extract_resume_text(pdf_file):

    if not pdf_file or not pdf_file.filename:
        raise ValueError("Please select a PDF file.")

    filename = secure_filename(pdf_file.filename)

    if not filename.lower().endswith(".pdf"):
        raise ValueError("Please upload a PDF file.")

    pdf_bytes = pdf_file.read()

    if not pdf_bytes:
        raise ValueError("The uploaded PDF is empty.")

    if not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError(
            "Invalid PDF file. Please upload the original PDF."
        )

    try:

        logging.info("PDF received: %s", filename)

        reader = PdfReader(
            BytesIO(pdf_bytes),
            strict=False
        )

        if reader.is_encrypted:

            result = reader.decrypt("")

            if not result:
                raise ValueError(
                    "This PDF is password-protected. "
                    "Please upload an unlocked PDF."
                )

        extracted_pages = []

        logging.info(
            "PDF contains %s pages",
            len(reader.pages)
        )

        for page_number, page in enumerate(reader.pages):

            try:

                page_text = page.extract_text() or ""

                if page_text.strip():
                    extracted_pages.append(page_text)

            except Exception:

                logging.exception(
                    "PDF page %s extraction failed",
                    page_number + 1
                )

        resume_text = "\n\n".join(extracted_pages).strip()

        if not resume_text:

            raise ValueError(
                "No readable text was found in this PDF. "
                "It may be scanned or image-based. "
                "Please upload a text-based PDF."
            )

        logging.info(
            "PDF extraction successful: %s characters",
            len(resume_text)
        )

        return resume_text[:MAX_RESUME_CHARS]

    except ValueError:
        raise

    except Exception as e:

        logging.exception("PDF EXTRACTION ERROR")

        raise ValueError(
            "PDF processing failed: " + str(e)[:300]
        )


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# --------------------------------------------------
# RESUME BUILDER
# --------------------------------------------------

@app.route("/build", methods=["GET", "POST"])
def build():

    if request.method == "POST":

        name = request.form.get("name", "")
        email = request.form.get("email", "")
        phone = request.form.get("phone", "")
        objective = request.form.get("objective", "")
        education = request.form.get("education", "")
        college = request.form.get("college", "")
        graduation = request.form.get("graduation", "")
        skills = request.form.get("skills", "")
        experience = request.form.get("experience", "")
        projects = request.form.get("projects", "")
        certifications = request.form.get("certifications", "")

        selected_template = request.form.get(
            "template",
            "professional"
        )

        allowed_templates = [
            "professional",
            "modern",
            "minimal",
            "creative"
        ]

        if selected_template not in allowed_templates:
            return "Invalid template selected.", 400

        photo = request.files.get("photo")

        if not photo or not photo.filename:
            return "Please upload your profile photo.", 400

        allowed_extensions = {
            "jpg",
            "jpeg",
            "png",
            "webp"
        }

        if "." not in photo.filename:
            return "Invalid photo filename.", 400

        extension = photo.filename.rsplit(".", 1)[-1].lower()

        if extension not in allowed_extensions:
            return "Please upload JPG, JPEG, PNG or WEBP.", 400

        upload_folder = os.path.join(
            app.root_path,
            "static",
            "uploads"
        )

        os.makedirs(upload_folder, exist_ok=True)

        photo_filename = str(uuid.uuid4()) + "." + extension

        photo_path = os.path.join(
            upload_folder,
            photo_filename
        )

        photo.save(photo_path)

        photo_url = "/static/uploads/" + photo_filename

        return render_template(
            "preview.html",
            name=name,
            email=email,
            phone=phone,
            objective=objective,
            education=education,
            college=college,
            graduation=graduation,
            skills=skills,
            experience=experience,
            projects=projects,
            certifications=certifications,
            photo_url=photo_url,
            selected_template=selected_template
        )

    return render_template("build.html")


# --------------------------------------------------
# RESUME ANALYSER
# --------------------------------------------------

@app.route("/analyze", methods=["GET", "POST"])
def analyze():

    if request.method == "POST":

        logging.info("========== ANALYSIS STARTED ==========")

        resume = request.files.get("resume")

        try:

            logging.info("STEP 1: Checking uploaded PDF")

            if not resume or not resume.filename:
                raise ValueError("Please select a PDF file.")

            logging.info(
                "Uploaded filename: %s",
                resume.filename
            )

            logging.info("STEP 2: Extracting PDF text")

            resume_text = extract_resume_text(resume)

            logging.info("STEP 3: PDF extraction successful")

            # SKILL DETECTION

            skills = [
                "PYTHON", "JAVA", "C", "C++",
                "HTML", "CSS", "JAVASCRIPT",
                "SQL", "FLASK", "DJANGO",
                "REACT", "NODE.JS", "MACHINE LEARNING",
                "DATA SCIENCE", "GIT", "GITHUB",
                "AWS", "EXCEL", "POWER BI"
            ]

            found_skills = []

            resume_lower = resume_text.lower()

            for skill in skills:

                if skill.lower() in resume_lower:
                    found_skills.append(skill)

            logging.info(
                "STEP 4: Detected skills: %s",
                found_skills
            )

            # AI ANALYSIS

            prompt = f"""
            Act as an expert resume analyst and career mentor.

            Analyse the following resume carefully.

            Provide your analysis using these headings:

            1. RESUME OVERVIEW
            2. KEY STRENGTHS
            3. WEAKNESSES
            4. MISSING INFORMATION
            5. ATS OPTIMIZATION SUGGESTIONS
            6. TECHNICAL SKILL IMPROVEMENTS
            7. FINAL RECOMMENDATIONS

            Give practical, specific and honest feedback.
            Do not invent qualifications or experience.
            Adapt suggestions to the candidate's experience.

            Resume:
            {resume_text}
            """

            logging.info("STEP 5: Requesting Gemini analysis")

            ai_analysis = get_career_response(prompt)

            logging.info("STEP 6: Preparing result page")

            return render_template(
                "result.html",
                resume_text=resume_text,
                found_skills=found_skills,
                ai_analysis=ai_analysis
            )

        except ValueError as e:

            logging.exception("RESUME VALIDATION ERROR")

            return str(e), 400

        except Exception as e:

            logging.exception("RESUME ANALYSIS ERROR")

            return (
                "Resume analysis failed: " + str(e)[:300]
            ), 500

        finally:

            logging.info("========== ANALYSIS FINISHED ==========")

    return render_template("analyze.html")


# --------------------------------------------------
# AI CAREER ASSISTANT
# --------------------------------------------------

@app.route("/chat", methods=["GET", "POST"])
def chat():

    if "messages" not in session:
        session["messages"] = []

    if request.method == "POST":

        user_message = request.form.get(
            "message",
            ""
        ).strip()

        if user_message:

            if len(user_message) > 2000:
                user_message = user_message[:2000]

            messages = session.get("messages", [])

            previous_messages = messages.copy()

            bot_reply = get_career_response(
                user_message,
                previous_messages
            )

            messages.append({
                "sender": "user",
                "text": user_message
            })

            messages.append({
                "sender": "bot",
                "text": bot_reply
            })

            session["messages"] = messages[-12:]

            session.modified = True

    return render_template(
        "chat.html",
        messages=session.get("messages", [])
    )


# --------------------------------------------------
# CLEAR CHAT
# --------------------------------------------------

@app.route("/clear_chat", methods=["POST"])
def clear_chat():

    session.pop("messages", None)

    return render_template(
        "chat.html",
        messages=[]
    )


# --------------------------------------------------
# RESUME OPTIMIZER
# --------------------------------------------------

@app.route("/optimize", methods=["GET", "POST"])
def optimize():

    if request.method == "POST":

        resume_text = request.form.get(
            "resume_text",
            ""
        ).strip()

        job_title = request.form.get(
            "job_title",
            ""
        ).strip()

        resume_file = request.files.get("resume")

        if not job_title:
            return "Please enter your target job role.", 400

        if resume_file and resume_file.filename:

            try:

                resume_text = extract_resume_text(resume_file)

            except ValueError as e:

                logging.exception("OPTIMIZER PDF ERROR")

                return str(e), 400

        if not resume_text:

            return (
                "Please upload a PDF resume or paste your resume text.",
                400
            )

        if len(resume_text) > MAX_RESUME_CHARS:

            return (
                "Please keep your resume under 10,000 characters.",
                400
            )

        prompt = f"""
        Act as a professional resume optimization expert.

        Target job role: {job_title}

        Improve the following resume for this target role.

        Requirements:

        1. Create a professional and clear resume.
        2. Improve grammar and sentence structure.
        3. Strengthen bullet points using action verbs.
        4. Suggest relevant keywords for the target role.
        5. Improve ATS compatibility.
        6. Preserve the candidate's real qualifications and experience.
        7. Never invent skills, achievements, education or work experience.
        8. Mark missing information as a suggestion.
        9. Clearly separate suggested improvements from verified details.

        Resume:
        {resume_text}
        """

        optimized_content = get_career_response(prompt)

        return render_template(
            "optimizer.html",
            optimized_content=optimized_content,
            resume_text=resume_text,
            job_title=job_title
        )

    return render_template(
        "optimizer.html",
        optimized_content=None,
        resume_text="",
        job_title=""
    )


# --------------------------------------------------
# FILE SIZE ERROR
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    return (
        "Your file is too large. Please upload a PDF smaller than 10 MB.",
        413
    )


# --------------------------------------------------
# APPLICATION ERROR
# --------------------------------------------------

@app.errorhandler(500)
def internal_server_error(error):

    logging.error(
        "FLASK INTERNAL SERVER ERROR: %s",
        error
    )

    return "Internal server error. Check the VS Code terminal.", 500


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True
    )