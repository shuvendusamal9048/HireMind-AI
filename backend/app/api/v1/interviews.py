from typing import Optional
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Body,
    Depends,
    HTTPException
)
from pydantic import BaseModel
from app.schemas.interview_login_schema import (
    InterviewLoginRequest
)

from sqlalchemy.ext.asyncio import (
    AsyncSession
)

from app.schemas.interview_login_schema import (
    InterviewLoginRequest
)

from app.db.session import (
    get_db
)

from app.repositories.interview_repository import (
    InterviewRepository
)

from app.schemas.interview_answer_schema import (
    InterviewSubmitRequest
)

from app.services.interview_evalution_service import (
    InterviewEvaluationService
)
from app.schemas.question_answer_schema import (
    SaveAnswerRequest
)

from datetime import datetime

from app.schemas.interview_event_schema import (
    InterviewEventRequest
)

from app.api.v1.dependencies.current_user import get_current_user

router = APIRouter(
    prefix="/interviews",
    tags=["Interviews"]
)

@router.get("/")
async def get_company_interviews(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    interviews = await InterviewRepository.get_all_by_company(
        db,
        current_user.company_id
    )

    data = []
    for it in interviews:
        app = it.application
        job_title = app.job.title if (app and hasattr(app, "job") and app.job) else "Software Position"
        data.append({
            "id": str(it.id),
            "application_id": str(app.id) if app else None,
            "application_status": app.status if app else None,
            "candidate_name": app.candidate_name if app else "Candidate",
            "job_title": job_title,
            "email": app.email if app else "",
            "interview_code": it.interview_code or "N/A",
            "password": it.candidate_password or "N/A",
            "scheduled_at": app.interview_date.isoformat() if (app and app.interview_date) else it.created_at.isoformat(),
            "interviewer": app.interviewer_name if (app and app.interviewer_name) else "AI Host",
            "is_completed": bool(it.is_completed),
            "status": (it.status or "COMPLETED") if it.is_completed else "SCHEDULED"
        })

    return data

@router.get("/{interview_id}")
async def get_interview(
    interview_id: str,
    db: AsyncSession = Depends(
        get_db
    )
):
    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    import json
    import re
    sectionA = []
    sectionB = None

    for q in interview.questions:
        q_text = str(q.question or "")
        options = [
            "A) Option A",
            "B) Option B",
            "C) Option C",
            "D) Option D"
        ]

        if isinstance(q_text, str) and q_text.strip().startswith("{"):
            try:
                parsed = json.loads(q_text)
                q_text = parsed.get("question", q_text)
                if "options" in parsed:
                    options = parsed["options"]
            except Exception:
                pass

        is_coding = "Section B" in q_text or "two_sum" in q_text or "Coding Challenge" in q_text

        if is_coding:
            sectionB = {
                "id": str(q.id),
                "title": "Section B — Python Coding Challenge",
                "problem": "Given a list of integers nums and an integer target, complete the Python function two_sum(nums, target) to return the indices [i, j] of the two numbers such that they add up to target.",
                "starterCode": "def two_sum(nums, target):\n    # Write code here\n    pass",
                "testCases": [
                    {"id": 1, "name": "Test Case 1", "input": "nums = [2, 7, 11, 15], target = 9", "expected": "[0, 1]"},
                    {"id": 2, "name": "Test Case 2", "input": "nums = [3, 2, 4], target = 6", "expected": "[1, 2]"},
                    {"id": 3, "name": "Test Case 3", "input": "nums = [3, 3], target = 6", "expected": "[0, 1]"}
                ]
            }
        else:
            sectionA.append({
                "id": str(q.id),
                "question": q_text,
                "options": options
            })

    # Sort sectionA by Q1..Q15 sequence
    def extract_q_num(item):
        match = re.search(r'Q(\d+)', item["question"])
        return int(match.group(1)) if match else 99

    sectionA.sort(key=extract_q_num)

    if not sectionB and len(interview.questions) > 0:
        last_q = interview.questions[-1]
        sectionB = {
            "id": str(last_q.id),
            "title": "Section B — Python Coding Challenge",
            "problem": "Given a list of integers nums and an integer target, complete the Python function two_sum(nums, target) to return the indices [i, j] of the two numbers such that they add up to target.",
            "starterCode": "def two_sum(nums, target):\n    # Write code here\n    pass",
            "testCases": [
                {"id": 1, "name": "Test Case 1", "input": "nums = [2, 7, 11, 15], target = 9", "expected": "[0, 1]"},
                {"id": 2, "name": "Test Case 2", "input": "nums = [3, 2, 4], target = 6", "expected": "[1, 2]"},
                {"id": 3, "name": "Test Case 3", "input": "nums = [3, 3], target = 6", "expected": "[0, 1]"}
            ]
        }

    return {
        "id": str(interview.id),
        "sectionA": sectionA,
        "sectionB": sectionB
    }

@router.post(
    "/{interview_id}/submit"
)
async def submit(
    interview_id: str,
    request:
    InterviewSubmitRequest,
    db: AsyncSession = Depends(
        get_db
    )
):

    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:

        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    return await (
        InterviewEvaluationService
        .submit_answers(
            db,
            interview,
            request
        )
    )

@router.get(
    "/{interview_id}/report"
)
async def get_report(
    interview_id: str,
    db: AsyncSession = Depends(
        get_db
    )
):

    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:

        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    app = interview.application
    events = sorted(
        interview.events or [],
        key=lambda e: e.created_at or datetime.min,
    )

    return {
        "interview_id":
            interview.id,
        "status":
            interview.status,
        "terminated_for_cheating":
            interview.status == "CHEATING_REJECTED",
        "application_id":
            str(interview.application_id),
        "application_status":
            app.status if app else None,
        "candidate_name":
            app.candidate_name if app else "Candidate",
        "candidate_email":
            app.email if app else "",
        "job_title":
            app.job.title if (app and getattr(app, "job", None)) else "Technical Position",
        "overall_score":
            interview.overall_score,
        "technical_score":
            interview.technical_score,
        "communication_score":
            interview.communication_score,
        "confidence_score":
            interview.confidence_score,
        "recommendation":
            interview.recommendation,
        "report":
            interview.report,
        "cheating_events": [
            {
                "event_type": e.event_type,
                "details": e.details,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in events
        ],
    }
@router.post(
    "/login"
)
async def login(
    request: InterviewLoginRequest,
    db: AsyncSession = Depends(
        get_db
    )
):
    interview = await (
        InterviewRepository
        .get_by_code(
            db,
            request.interview_code
        )
    )

    if (
        not interview
        or
        interview.candidate_password
        != request.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid interview access code or candidate password."
        )

    if interview.status == "CHEATING_REJECTED":
        raise HTTPException(
            status_code=400,
            detail="Your exam was locked due to proctoring violations. Contact HR for re-exam approval."
        )

    if interview.is_completed:
        raise HTTPException(
            status_code=400,
            detail="Interview session already completed. You have already submitted your examination for this position."
        )

    return {
        "interview_id": str(interview.id),
        "status": interview.status,
        "candidate_name":
            interview.application.candidate_name if interview.application else "Candidate",
        "message":
            "Login successful"
    }

@router.post(
    "/{interview_id}/start"
)
async def start_interview(
    interview_id: str,
    db: AsyncSession = Depends(
        get_db
    )
):

    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    if interview.is_started:
        return {
            "message":
                "Interview already started"
        }

    interview.is_started = True
    interview.status = "IN_PROGRESS"
    interview.started_at = datetime.utcnow()

    await db.commit()

    return {
        "message":
            "Interview started"
    }


@router.get(
    "/{interview_id}/progress"
)
async def get_progress(
    interview_id: str,
    db: AsyncSession = Depends(
        get_db
    )
):

    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    answered = len(
        [
            q
            for q in interview.questions
            if q.answer
        ]
    )

    return {
        "total_questions":
            len(
                interview.questions
            ),

        "answered":
            answered,

        "remaining":
            len(
                interview.questions
            )
            -
            answered
    }

class InterviewFinishRequest(BaseModel):
    terminated_for_cheating: bool = False
    reason: Optional[str] = None


class InterviewDecisionRequest(BaseModel):
    decision: str
    date: Optional[str] = None
    time: Optional[str] = None
    venue: Optional[str] = None


@router.post(
    "/{interview_id}/finish"
)
async def finish(
    interview_id: str,
    request: Optional[InterviewFinishRequest] = Body(default=None),
    db: AsyncSession = Depends(
        get_db
    )
):

    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    is_cheating = bool(request and request.terminated_for_cheating)

    if interview.is_completed and not is_cheating:
        return {
            "message":
                "Interview already completed"
        }

    interview.is_completed = True
    interview.ended_at = datetime.utcnow()

    if is_cheating:
        reason_text = (request.reason if request and request.reason else "Proctoring violation")
        interview.status = "CHEATING_REJECTED"
        interview.recommendation = "REJECTED_CHEATING"
        interview.report = f"Rejected for cheating: {reason_text}"
        if interview.application:
            interview.application.status = "CHEATING_REJECTED"
            interview.application.is_shortlisted = False
    else:
        interview.status = "COMPLETED"

    await db.commit()

    return {
        "message":
            "Interview terminated for cheating" if is_cheating else "Interview finished",
        "status": interview.status,
    }


@router.post("/{interview_id}/re-exam")
async def allow_reexam(
    interview_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    from app.services.email_service import EmailService

    interview = await InterviewRepository.get_by_id(db, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    interview.is_completed = False
    interview.is_started = False
    interview.status = "PENDING"
    interview.started_at = None
    interview.ended_at = None
    interview.technical_score = None
    interview.communication_score = None
    interview.confidence_score = None
    interview.overall_score = None
    interview.recommendation = None
    interview.report = None

    for q in interview.questions or []:
        q.answer = None
        q.score = None
        q.feedback = None

    if interview.application:
        interview.application.status = "INTERVIEW_SCHEDULED"

    await InterviewRepository.add_event(
        db,
        interview.id,
        "RE_EXAM_GRANTED",
        "HR reset the exam and granted another attempt.",
    )

    await db.commit()

    app = interview.application
    email_sent = False
    recipient_email = app.email if app else ""
    if app and app.email:
        job_title = app.job.title if getattr(app, "job", None) else "Technical Position"
        email_sent = await EmailService.send_reexam_email(
            app.email,
            app.candidate_name,
            job_title,
            interview.interview_code or "",
            interview.candidate_password or "",
        )

    return {
        "message": (
            f"Re-exam granted and notification email sent to {recipient_email}."
            if email_sent
            else "Re-exam granted, but email delivery failed. Check backend logs."
        ),
        "status": interview.status,
        "email_sent": email_sent,
        "recipient_email": recipient_email,
    }


@router.post("/{interview_id}/decision")
async def hr_interview_decision(
    interview_id: str,
    request: InterviewDecisionRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    from app.services.email_service import EmailService

    interview = await InterviewRepository.get_by_id(db, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    app = interview.application
    if not app:
        raise HTTPException(status_code=404, detail="Candidate application not found")

    job_title = app.job.title if getattr(app, "job", None) else "Technical Position"
    decision = request.decision.strip().upper()

    if decision == "REJECT":
        app.status = "REJECTED"
        app.is_shortlisted = False
        interview.recommendation = "REJECTED_BY_HR"
        await InterviewRepository.add_event(
            db,
            interview.id,
            "HR_REJECTED",
            "Candidate rejected by HR after reviewing interview report.",
        )
        await db.commit()

        email_sent = False
        if app.email:
            email_sent = await EmailService.send_rejection_email(
                app.email,
                app.candidate_name,
                job_title,
            )

        return {
            "message": (
                f"Candidate rejected and rejection email sent to {app.email}."
                if email_sent
                else "Candidate rejected, but email delivery failed. Check backend logs."
            ),
            "application_status": app.status,
            "recommendation": interview.recommendation,
            "email_sent": email_sent,
            "recipient_email": app.email or "",
        }

    if decision == "SHORTLIST_ROUND_2":
        if not request.date or not request.time or not request.venue:
            raise HTTPException(
                status_code=400,
                detail="Date, time, and venue are required for Round 2 shortlisting.",
            )

        app.status = "ROUND_2_SCHEDULED"
        app.is_shortlisted = True
        interview.recommendation = "SHORTLISTED_ROUND_2"
        await InterviewRepository.add_event(
            db,
            interview.id,
            "ROUND_2_SHORTLISTED",
            f"Date: {request.date}, Time: {request.time}, Venue: {request.venue}",
        )
        await db.commit()

        email_sent = False
        if app.email:
            email_sent = await EmailService.send_round2_shortlist_email(
                app.email,
                app.candidate_name,
                job_title,
                request.date,
                request.time,
                request.venue,
            )

        return {
            "message": (
                f"Candidate shortlisted for Round 2 and invitation email sent to {app.email}."
                if email_sent
                else "Candidate shortlisted for Round 2, but email delivery failed. Check backend logs."
            ),
            "application_status": app.status,
            "recommendation": interview.recommendation,
            "email_sent": email_sent,
            "recipient_email": app.email or "",
        }

    raise HTTPException(status_code=400, detail="Unsupported decision value")

@router.post(
    "/{interview_id}/submit"
)
async def submit_interview(
    interview_id: str,
    request: InterviewSubmitRequest,
    db: AsyncSession = Depends(
        get_db
    )
):
    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    return await (
        InterviewEvaluationService
        .submit_answers(
            db,
            interview,
            request
        )
    )
@router.post(
    "/questions/{question_id}/answer"
)
async def save_answer(
    question_id: str,
    request: SaveAnswerRequest,
    db: AsyncSession = Depends(
        get_db
    )
):
    question = await (
    InterviewRepository
    .get_question(
        db,
        question_id
    )
    )

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    question.answer = request.answer

    await (
        InterviewRepository
        .save_answer(
            db,
            question
        )
    )

    await db.commit()

    return {
        "message":
            "Answer saved"
    }
@router.get(
    "/{interview_id}/questions"
)
async def get_questions(
    interview_id: str,
    db: AsyncSession = Depends(
        get_db
    )
):

    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    return [
        {
            "id": q.id,
            "question": q.question,
            "answer": q.answer,
            "score": q.score,
            "feedback": q.feedback
        }
        for q in interview.questions
    ]

@router.post(
    "/{interview_id}/event"
)
async def add_event(
    interview_id: str,
    request: InterviewEventRequest,
    db: AsyncSession = Depends(
        get_db
    )
):

    interview = await (
        InterviewRepository
        .get_by_id(
            db,
            interview_id
        )
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    await (
        InterviewRepository
        .add_event(
            db,
            interview_id,
            request.event_type,
            request.details
        )
    )

    await db.commit()

    return {
        "message":
            "Event saved"
    }


from fastapi import File, UploadFile
import os
import uuid

@router.post("/{interview_id}/video-proctoring")
async def upload_proctoring_video(
    interview_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    interview = await InterviewRepository.get_by_id(db, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    ext = os.path.splitext(file.filename)[1] or ".webm"
    filename = f"proctoring_{interview_id}_{uuid.uuid4().hex[:6]}{ext}"

    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    upload_dir = os.path.join(base_dir, "uploads", "proctoring")
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, filename)

    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    video_url = f"/uploads/proctoring/{filename}"
    current_urls = interview.proctoring_video_url or ""
    new_urls = f"{current_urls},{video_url}" if current_urls else video_url

    interview.proctoring_video_url = new_urls
    if interview.application:
        interview.application.proctoring_video_url = new_urls

    await db.commit()

    return {
        "message": "Proctoring video uploaded successfully",
        "video_url": video_url
    }

@router.post("/{interview_id}/screenshot")
async def upload_screenshot(
    interview_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    interview = await InterviewRepository.get_by_id(db, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    ext = os.path.splitext(file.filename)[1] or ".jpg"
    filename = f"screenshot_{interview_id}_{uuid.uuid4().hex[:6]}{ext}"

    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    upload_dir = os.path.join(base_dir, "uploads", "proctoring")
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, filename)

    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    screenshot_url = f"/uploads/proctoring/{filename}"

    # Append to existing URL as a comma-separated list
    current_urls = interview.proctoring_video_url or ""
    if current_urls:
        new_urls = f"{current_urls},{screenshot_url}"
    else:
        new_urls = screenshot_url

    interview.proctoring_video_url = new_urls
    if interview.application:
        interview.application.proctoring_video_url = new_urls

    await db.commit()

    return {
        "message": "Screenshot uploaded successfully",
        "screenshot_url": screenshot_url
    }


@router.post("/{interview_id}/proctor-frame")
async def analyze_proctor_frame(
    interview_id: str,
    file: UploadFile = File(...),
):
    import asyncio
    from app.services.proctoring_ai_service import ProctoringAIService

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty frame uploaded")

    try:
        result = await asyncio.to_thread(
            ProctoringAIService.analyze_frame,
            contents,
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Frame analysis error: {e}")