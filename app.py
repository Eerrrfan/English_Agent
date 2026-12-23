import os
import uuid
import json
from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

import streamlit as st
from dotenv import load_dotenv

# Streamlit page configuration must be the first Streamlit command.
st.set_page_config(
    page_title="English Placement Test",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_dotenv()
st.title("🎓 English Language Placement Test")
st.caption("Adaptive 5-question exam | CEFR-based assessment | Automatic saving")

# Show import/configuration errors inside the page instead of leaving a blank screen.
try:
    import db
    from engine import FIRST, make_model, build_graph
    from policy import summarize
except Exception as exc:
    st.error("The application could not load its Python modules.")
    st.exception(exc)
    st.info("Check that db.py, engine.py, and policy.py are in the same folder as app.py.")
    st.stop()

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    )
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False


def new_exam(student: str, model: str) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "student": student,
        "model": model,
        "records": [],
        "question": dict(FIRST),
        "usage": [],
        "pending": "",
        "report": None,
        "completed_at": None,
        "current_level": "B1",
        "assessment_version": "2.0",
    }


def valid_state(payload: dict) -> dict:
    required = {
        "id", "student", "model", "records", "question",
        "usage", "pending", "report"
    }
    if not isinstance(payload, dict) or not required.issubset(payload):
        raise ValueError("The saved exam data is incomplete or invalid.")
    uuid.UUID(str(payload["id"]))
    if not isinstance(payload["records"], list) or len(payload["records"]) > 5:
        raise ValueError("The saved exam contains an invalid number of answers.")
    if not isinstance(payload["question"], dict):
        raise ValueError("The saved question data is invalid.")
    return payload


def safe_filename(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in value)
    return cleaned.strip("_") or "student"


def generate_report_pdf(exam: dict, summary: dict) -> bytes:
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError("ReportLab is not installed. Run: pip install reportlab")

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=17 * mm,
        title="English Placement Report",
        author="English Placement Assessment",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=17, leading=22, alignment=1,
        textColor=colors.HexColor("#17365D"), spaceAfter=6 * mm,
    )
    heading_style = ParagraphStyle(
        "ReportHeading", parent=styles["Heading2"], fontSize=11,
        textColor=colors.HexColor("#245A85"), spaceBefore=4 * mm,
        spaceAfter=2 * mm, keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "ReportBody", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=9, leading=13, spaceAfter=2 * mm,
    )
    small_style = ParagraphStyle(
        "ReportSmall", parent=body_style, fontSize=8, leading=11,
    )

    def paragraph(value, style=body_style):
        safe_text = escape(str(value if value is not None else ""))
        return Paragraph(safe_text.replace("\n", "<br/>"), style)

    report = exam.get("report") or {}
    story = [paragraph("ENGLISH LANGUAGE PLACEMENT REPORT", title_style)]
    story.extend([
        paragraph(f"Student: {exam.get('student', '')}"),
        paragraph(f"Completion date: {exam.get('completed_at') or 'Not recorded'}"),
        paragraph("OVERALL CEFR ASSESSMENT", heading_style),
    ])

    overview_rows = [
        [paragraph("Estimated level"), paragraph("Estimated range"), paragraph("Confidence")],
        [paragraph(summary.get("level")), paragraph(summary.get("range")),
         paragraph(summary.get("confidence"))],
    ]
    overview = Table(overview_rows, colWidths=[56 * mm, 56 * mm, 56 * mm])
    overview.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#EAF1F8")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCD6E0")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(overview)

    story.extend([
        paragraph("TEACHER'S OVERALL FEEDBACK", heading_style),
        paragraph(report.get("summary_fa", "")),
        paragraph("STRENGTHS", heading_style),
    ])
    for item in report.get("strengths_fa", []):
        story.append(paragraph(f"- {item}"))

    story.append(paragraph("AREAS FOR IMPROVEMENT", heading_style))
    for item in report.get("weaknesses_fa", []):
        story.append(paragraph(f"- {item}"))

    story.append(paragraph("7-DAY STUDY PLAN", heading_style))
    for day, item in enumerate(report.get("study_plan_fa", []), 1):
        story.append(paragraph(f"Day {day}: {item}"))

    story.append(paragraph("SKILL ASSESSMENT", heading_style))
    skill_labels = {
        "grammar": "Grammar",
        "vocabulary": "Vocabulary",
        "coherence": "Coherence",
        "task": "Task achievement",
        "reading": "Reading comprehension",
    }
    score_rows = [[paragraph("Skill"), paragraph("Average score")]]
    for field, label in skill_labels.items():
        values = [
            row.get("evaluation", {}).get(field)
            for row in exam.get("records", [])
            if row.get("evaluation", {}).get(field) is not None
        ]
        score = f"{sum(values) / len(values):.1f}/5" if values else "Not assessed"
        score_rows.append([paragraph(label), paragraph(score)])

    scores_table = Table(score_rows, colWidths=[112 * mm, 56 * mm], repeatRows=1)
    scores_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCD6E0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F3F6FA")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(scores_table)

    story.extend([PageBreak(), paragraph("QUESTIONS, ANSWERS AND FEEDBACK", title_style)])
    for number, row in enumerate(exam.get("records", []), 1):
        question = row.get("question", {})
        evaluation = row.get("evaluation", {})
        story.append(paragraph(
            f"QUESTION {number} - {question.get('level', 'N/A')} "
            f"({question.get('skill', 'N/A')})", heading_style
        ))
        if question.get("passage"):
            story.extend([
                paragraph("Reading passage:", small_style),
                paragraph(question.get("passage")),
            ])
        story.extend([
            paragraph("Question:", small_style),
            paragraph(question.get("text", "")),
            paragraph("Student answer:", small_style),
            paragraph(row.get("answer", "")),
            paragraph(f"Estimated CEFR level: {evaluation.get('level', 'N/A')}"),
            paragraph("Examiner feedback:", small_style),
            paragraph(evaluation.get("reason_fa", "")),
            paragraph(f"Independent examiner agreement: {evaluation.get('examiner_agreement', 'Not recorded')}", small_style),
        ])
        for error in evaluation.get("errors", []):
            story.extend([
                paragraph(f"Original: {error.get('original', '')}", small_style),
                paragraph(f"Correction: {error.get('correction', '')}", small_style),
                paragraph(f"Explanation: {error.get('explanation_fa', '')}", small_style),
            ])
        story.append(Spacer(1, 4 * mm))

    story.append(paragraph(
        "This is an indicative educational assessment. Speaking and listening were not tested. "
        "It is not an official CEFR certificate.", small_style
    ))
    document.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


# Sidebar: start or resume an exam.
with st.sidebar:
    st.header("Student information")
    student_name = st.text_input(
        "Student name (use exactly the same name to resume)", max_chars=100
    ).strip()
    api_key = st.text_input(
        "Groq API key", type="password", value=os.getenv("GROQ_API_KEY", "")
    ).strip()
    selected_model = st.text_input(
        "Groq model", value=os.getenv("MODEL", "openai/gpt-oss-20b"), max_chars=150
    ).strip()

    if st.button("Start / Resume exam", disabled=not student_name, use_container_width=True):
        try:
            active_exam = db.get_active(student_name)
            if active_exam:
                st.session_state.exam = valid_state(active_exam["payload"])
                st.success("Your unfinished exam has been restored.")
            else:
                created_exam = new_exam(student_name, selected_model)
                db.save(created_exam["id"], student_name, selected_model, created_exam)
                st.session_state.exam = created_exam
            st.rerun()
        except Exception as exc:
            st.error("Could not start or restore the exam.")
            st.exception(exc)

    if student_name:
        try:
            previous_exams = db.history(student_name)
            finished_count = sum(1 for item in previous_exams if item.get("status") == "finished")
            if finished_count:
                st.caption(f"Previously completed exams: {finished_count}")
        except Exception as exc:
            st.caption(f"Exam history is temporarily unavailable: {type(exc).__name__}")

# Landing screen.
if "exam" not in st.session_state:
    st.info("Enter the student's name in the sidebar, then click Start / Resume exam.")
    st.markdown("### Exam structure")
    st.write("The assessment contains five written tasks, including writing, grammar, vocabulary and one reading-comprehension task.")
    st.write("The system saves progress so the student can resume an unfinished exam using the same name.")
    st.stop()

exam = st.session_state.exam

# Completed exam report.
if exam.get("report"):
    try:
        summary = summarize(exam.get("records", []))
    except Exception as exc:
        st.error("The exam is complete, but the summary could not be calculated.")
        st.exception(exc)
        st.stop()

    st.success("Examination completed.")
    st.header("English placement report")
    st.write(f"**Student:** {exam.get('student', '')}")
    st.write(f"**Completion date:** {exam.get('completed_at') or 'Not recorded'}")
    st.metric("Estimated CEFR level", summary.get("level", "Not available"))
    st.write(
        f"**Estimated range:** {summary.get('range', 'N/A')}  |  "
        f"**Confidence:** {summary.get('confidence', 'N/A')}"
    )

    report_data = exam.get("report", {})
    st.subheader("Overall feedback")
    st.write(report_data.get("summary_fa", "No summary was generated."))
    st.subheader("Strengths")
    for item in report_data.get("strengths_fa", []):
        st.write(f"✓ {item}")
    st.subheader("Areas for improvement")
    for item in report_data.get("weaknesses_fa", []):
        st.write(f"• {item}")
    st.subheader("7-day study plan")
    for index, item in enumerate(report_data.get("study_plan_fa", []), 1):
        st.write(f"**Day {index}:** {item}")

    st.subheader("Skill assessment")
    skill_labels = [
        ("grammar", "Grammar"),
        ("vocabulary", "Vocabulary"),
        ("coherence", "Coherence"),
        ("task", "Task achievement"),
        ("reading", "Reading comprehension"),
    ]
    for field, label in skill_labels:
        values = [
            row.get("evaluation", {}).get(field)
            for row in exam.get("records", [])
            if row.get("evaluation", {}).get(field) is not None
        ]
        st.write(f"{label}: {sum(values) / len(values):.1f}/5" if values else f"{label}: Not assessed")

    with st.expander("Questions, answers and corrections"):
        for index, row in enumerate(exam.get("records", []), 1):
            question = row.get("question", {})
            evaluation = row.get("evaluation", {})
            st.markdown(
                f"### Question {index} - {question.get('level', 'N/A')} "
                f"({question.get('skill', 'N/A')})"
            )
            if question.get("passage"):
                st.write(question["passage"])
            st.write(question.get("text", ""))
            st.write(row.get("answer", ""))
            st.write(evaluation.get("reason_fa", ""))
            st.caption(f"Independent examiner agreement: {evaluation.get('examiner_agreement', 'Not recorded')}")
            with st.expander("View independent examiner assessments"):
                first = row.get("first_evaluation", {})
                second = row.get("review", {})
                st.write(f"Examiner A: {first.get('level', 'N/A')} — {first.get('reason_fa', '')}")
                st.write(f"Examiner B: {second.get('level', 'N/A')} — {second.get('reason_fa', '')}")
            for error in evaluation.get("errors", []):
                st.write(
                    f"{error.get('original', '')} → {error.get('correction', '')} "
                    f"— {error.get('explanation_fa', '')}"
                )

    st.caption(
        "Indicative written placement only. Speaking and listening were not tested; "
        "this is not an official CEFR certificate."
    )
    st.divider()
    st.subheader("Download and print report")

    if REPORTLAB_AVAILABLE:
        try:
            pdf_data = generate_report_pdf(exam, summary)
            st.download_button(
                "Download printable PDF report",
                data=pdf_data,
                file_name=f"CEFR_Report_{safe_filename(exam.get('student', 'student'))}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key=f"pdf_{exam['id']}",
            )
        except Exception as exc:
            st.error("The PDF report could not be generated.")
            st.exception(exc)
    else:
        st.warning("PDF support is not installed. Run: pip install reportlab")

    json_report = {
        "student": exam.get("student"),
        "completed_at": exam.get("completed_at"),
        "summary": summary,
        "report": report_data,
        "records": exam.get("records", []),
    }
    st.download_button(
        "Download report data (JSON)",
        data=json.dumps(json_report, ensure_ascii=False, indent=2),
        file_name="cefr_report.json",
        mime="application/json",
        use_container_width=True,
    )
    st.stop()

# Active exam screen.
records = exam.get("records", [])
question_number = len(records)
if question_number >= 5:
    st.error("Five answers have been recorded, but the final report is missing. Check engine.py report generation.")
    st.stop()

question = exam.get("question", {})
if not isinstance(question, dict) or not question.get("text"):
    st.error("The current question is missing or invalid in the saved exam.")
    st.stop()

st.subheader("Adaptive examination progress")
st.progress(question_number / 5)
st.write(f"**Question {question_number + 1} of 5**")
st.caption(
    f"Skill: {str(question.get('skill', 'writing')).title()}  |  "
    f"Adaptive difficulty: {question.get('level', 'A1')}"
)

if question.get("passage"):
    st.subheader("Reading passage")
    st.info(question["passage"])

st.markdown(f"### {question['text']}")

with st.form(f"answer_form_{exam['id']}_{question_number}", clear_on_submit=False):
    answer_text = st.text_area(
        "Your answer in English",
        value=exam.get("pending", ""),
        height=190,
        max_chars=6000,
        placeholder="Write your answer in English...",
    )
    submit_answer = st.form_submit_button(
        "Submit answer and continue",
        disabled=not api_key,
        use_container_width=True,
    )

if not api_key:
    st.warning("Enter your Groq API key in the sidebar before submitting an answer.")

if submit_answer:
    if not answer_text.strip():
        st.warning("Please write an answer before continuing.")
        st.stop()

    # Preserve the answer in Streamlit state before any external operation.
    exam["pending"] = answer_text.strip()
    st.session_state.exam = exam

    try:
        # Persist the pending answer before calling the model.
        db.save(exam["id"], exam["student"], exam["model"], exam)

        with st.spinner("The AI examiner is evaluating your answer..."):
            graph = build_graph(make_model(api_key, exam["model"]))
            result = graph.invoke({
                "records": exam.get("records", []),
                "question": question,
                "answer": exam["pending"],
                "usage": exam.get("usage", []),
            })

        exam["records"] = result.get("records", exam.get("records", []))
        exam["current_level"] = result.get("current_level", exam.get("current_level", question.get("level", "B1")))
        exam["usage"] = result.get("usage", exam.get("usage", []))
        exam["pending"] = ""

        if result.get("report"):
            exam["report"] = result["report"]
            exam["completed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        else:
            next_question = result.get("next_question")
            if not next_question:
                raise ValueError("The adaptive engine did not return the next question.")
            exam["question"] = next_question

        db.save(exam["id"], exam["student"], exam["model"], exam)
        st.session_state.exam = exam
        st.rerun()

    except Exception as exc:
        # Keep the answer in the current Streamlit session even if MySQL is unavailable.
        st.session_state.exam = exam
        st.error(f"Processing error: {type(exc).__name__}: {exc}")
        st.warning(
            "Your answer is still held in this browser session. Do not close or refresh "
            "the page until the database connection is restored."
        )
        st.code(exam.get("pending", ""), language="text")
