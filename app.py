import os
<<<<<<< HEAD
import uuid
=======
>>>>>>> nexthire-safety
from flask import Flask, render_template, request, session
from PyPDF2 import PdfReader
from io import BytesIO
from dotenv import load_dotenv
from google import genai
<<<<<<< HEAD
from google.genai import types    

=======
from google.genai import types
>>>>>>> nexthire-safety

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "change-this-before-deployment"
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-3.5-flash-lite"


# Initialize Gemini AI
def get_career_response(message, previous_messages=None):

    if not GEMINI_API_KEY:
        return "AI service is not configured. Please check the API key."

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)

        contents = []

        # Include previous conversation for context
        for item in (previous_messages or [])[-10:]:
            role = "user" if item["sender"] == "user" else "model"

            contents.append({
                "role": role,
                "parts": [{"text": item["text"]}]
            })

        # Add current question
        contents.append({
            "role": "user",
            "parts": [{"text": message}]
        })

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

                Give natural, detailed and useful answers.

                Avoid repeating previous answers.
                Understand the conversation context.
                Give practical examples when useful.
                Use numbered steps for instructions.
                Ask relevant follow-up questions when needed.

                Adapt your answers to the user's experience level.
                Be encouraging but professional.

                If a question is unrelated to careers,
                politely explain your main area of expertise.
                Never invent job openings or company information.
                """,
                temperature=0.8,
                max_output_tokens=800
            )
        )

        answer = response.text

        client.close()

        if answer:
            return answer.strip()

        return "I couldn't generate a response. Please try again."

    except Exception as e:
        print("Gemini Error:", str(e))
        return (
            "I'm having trouble connecting to the AI service. "
            "Please try again in a moment."
        )


@app.route("/")
def home():
    return render_template("index.html")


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

<<<<<<< HEAD
        # Selected CV template
        selected_template = request.form.get(
            "template", "professional"
        )

        allowed_templates = [
            "professional", "modern", "minimal", "creative"
        ]

        if selected_template not in allowed_templates:
            return "Invalid template selected."

        # Profile photo upload
        photo = request.files.get("photo")

        if not photo or not photo.filename:
            return "Please upload your profile photo."

        allowed_extensions = {"jpg", "jpeg", "png", "webp"}

        if "." not in photo.filename:
            return "Invalid photo filename."

        extension = photo.filename.rsplit(".", 1)[-1].lower()

        if extension not in allowed_extensions:
            return "Please upload JPG, JPEG, PNG or WEBP."

        # Create upload folder
        upload_folder = os.path.join(
            app.root_path, "static", "uploads"
        )

        os.makedirs(upload_folder, exist_ok=True)

        # Generate unique photo filename
        photo_filename = str(uuid.uuid4()) + "." + extension

        photo_path = os.path.join(
            upload_folder, photo_filename
        )

        photo.save(photo_path)

        photo_url = "/static/uploads/" + photo_filename

        # Generate resume preview
=======
>>>>>>> nexthire-safety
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
<<<<<<< HEAD
            certifications=certifications,
            photo_url=photo_url,
            selected_template=selected_template
=======
            certifications=certifications
>>>>>>> nexthire-safety
        )

    return render_template("build.html") 

@app.route("/analyze", methods=["GET", "POST"])
def analyze():

    if request.method == "POST":

        resume = request.files.get("resume")

        if not resume or not resume.filename:
            return "Please select a resume."

        if not resume.filename.lower().endswith(".pdf"):
            return "Please upload a PDF file."

        try:
            pdf_file = BytesIO(resume.read())
            reader = PdfReader(pdf_file)

            resume_text = ""

            for page in reader.pages:
                resume_text += page.extract_text() or ""

            if not resume_text.strip():
                return "No readable text found in this PDF."

            # Detect technical skills
            skills = [
                "PYTHON", "JAVA", "C", "C++",
                "HTML", "CSS", "JAVASCRIPT",
                "SQL", "FLASK", "DJANGO",
                "REACT", "NODE.JS", "MACHINE LEARNING",
                "DATA SCIENCE", "GIT", "GITHUB",
                "AWS", "EXCEL", "POWER BI"
            ]

            found_skills = []

            for skill in skills:
                if skill.lower() in resume_text.lower():
                    found_skills.append(skill)

            # Generate AI resume feedback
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
            {resume_text[:10000]}
            """

            ai_analysis = get_career_response(prompt)

            return render_template(
                "result.html",
                resume_text=resume_text,
                found_skills=found_skills,
                ai_analysis=ai_analysis
            )

        except Exception as e:
            print("Resume Analysis Error:", str(e))
            return "Unable to analyse this PDF. Please try another file."

    return render_template("analyze.html")

# AI Career Assistant
@app.route("/chat", methods=["GET", "POST"])
def chat():

    if "messages" not in session:
        session["messages"] = []

    if request.method == "POST":

        user_message = request.form.get(
            "message", ""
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

            # Keep recent conversation
            session["messages"] = messages[-12:]
            session.modified = True

    return render_template(
        "chat.html",
        messages=session.get("messages", [])
    )


@app.route("/clear_chat", methods=["POST"])
def clear_chat():

    session.pop("messages", None)

    return render_template(
        "chat.html",
        messages=[]
    )
@app.route("/optimize", methods=["GET", "POST"])
def optimize():
    if request.method == "POST":
        resume_text = request.form.get("resume_text", "").strip()
        job_title = request.form.get("job_title", "").strip()

        if not resume_text or not job_title:
            return "Please enter your resume and target job role."

        if len(resume_text) > 10000:
            return "Please keep your resume under 10,000 characters."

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
        8. Mark any missing information as a suggestion instead of making it up.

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

    return render_template("optimizer.html")

if __name__ == "__main__":
    app.run(debug=True)