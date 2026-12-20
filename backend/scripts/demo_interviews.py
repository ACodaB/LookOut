"""
Fictional interview sessions for the public demo (no LLM calls).
Called from scripts/build_demo.py after the sample applications are added.

Shapes match app/services/interview_prep.py exactly:
  questions  -> JSON list[str]
  transcript -> JSON list of {role, kind, q_index, content, ...}
  evaluation -> JSON final report (numbers computed the same way as finish_session)
"""
import json
from datetime import datetime, timedelta, timezone

from app.models import Application, InterviewSession


# ---------- small builders ----------
def _q(i, text):
    return {"role": "interviewer", "kind": "question", "q_index": i, "content": text}


def _fu(i, text):
    return {"role": "interviewer", "kind": "followup", "q_index": i, "content": text}


def _skip(i, text):
    return {"role": "system", "kind": "skipped", "q_index": i, "content": text}


def _a(i, content, score, feedback, strengths, weak, structure=None):
    e = {
        "role": "candidate", "q_index": i, "content": content, "score": score,
        "feedback": feedback, "strengths": strengths, "weak_areas": weak,
    }
    if structure:  # only the first answer to a question carries a structure
        e["answer_structure"] = structure
    return e


def _report(itype, questions, transcript, summary, strengths, improvements, plan, readiness):
    answers = [t for t in transcript if t["role"] == "candidate"]
    skipped = sum(1 for t in transcript if t.get("kind") == "skipped")
    scores = [a["score"] for a in answers]
    weak: dict[str, int] = {}
    for a in answers:
        for w in a["weak_areas"]:
            k = w.strip().lower()
            if k:
                weak[k] = weak.get(k, 0) + 1
    top = [{"area": k, "count": v}
           for k, v in sorted(weak.items(), key=lambda kv: kv[1], reverse=True)[:5]]
    return {
        "interview_type": itype,
        "average_score": round(sum(scores) / len(scores), 1),
        "questions_answered": len(answers),
        "questions_skipped": skipped,
        "total_questions": len(questions),
        "top_weak_areas": top,
        "overall_summary": summary,
        "strengths": strengths,
        "improvements": improvements,
        "practice_plan": plan,
        "readiness": readiness,
    }


# ---------- session 1: HR screen (completed) ----------
def _hr(co, title):
    qs = [
        f"Tell me about yourself and what led you to apply for the {title} role at {co}.",
        f"Why {co}, and what about this role stands out compared with others you have looked at?",
        "What is your biggest strength, and what is one weakness you are actively working on?",
        "Where do you see yourself in three years?",
        "What are your salary expectations, and when could you start?",
        "Do you have any questions for us?",
    ]
    t = [
        _q(0, qs[0]),
        _a(0,
           "I'm a recent computer science graduate who has mostly built Python backends and small LLM "
           f"applications. I applied to {co} because the {title} role mixes backend work with applied AI, "
           "which is what I enjoy most.",
           7,
           "Clear and concise, and the link between your background and the role is easy to follow. It stays "
           "a little generic: one concrete project with a result would make the opening much more memorable.",
           ["Concise", "Connects background to the role"],
           ["no concrete example"],
           ["One-line summary of who you are", "Your strongest relevant project and its result",
            "Why this role and company next"]),
        _q(1, qs[1]),
        _a(1,
           "I like the product and I think the company is growing fast, so it would be a good place to learn.",
           5,
           "This could be said about almost any company. Nothing here shows you looked into the team, the "
           "product or the problems this role would work on, and 'good place to learn' puts your benefit first.",
           ["Honest tone"],
           ["generic motivation", "no company research"],
           ["One specific thing about the product or team", "How your skills fit that problem",
            "What you would contribute in the first year"]),
        _fu(1, f"What specifically about {co}'s product or engineering work caught your attention?"),
        _a(1,
           f"I read the engineering posts on the careers page. The way the team uses data pipelines to "
           "power search is close to a project I built, so I could contribute quickly.",
           7,
           "Much better: you now name something specific and tie it to your own project. Say which project and "
           "what it achieved to make the fit believable.",
           ["Specific reference to the company", "Links to own experience"],
           ["no concrete example"]),
        _q(2, qs[2]),
        _a(2,
           "My strength is breaking a vague problem into small steps and shipping them. My weakness is that I "
           "sometimes spend too long polishing; I now set a time limit per task and review scope with a teammate.",
           8,
           "A solid answer: the strength is concrete, and the weakness is real, not a disguised strength, and "
           "comes with a mitigation you actually use.",
           ["Honest weakness", "Shows a mitigation"],
           [],
           ["Strength with a short example", "Real weakness, stated plainly",
            "What you do about it now"]),
        _skip(4, qs[4]),
        _q(5, qs[5]),
        _a(5,
           "Yes. What does success look like in the first three months?",
           6,
           "A good question, but one question alone feels thin at the end of a screen. Prepare two or three "
           "that show you thought about the team, the work and how you will be evaluated.",
           ["Forward-looking question"],
           ["too few questions"],
           ["Question about the team or work", "Question about success or growth",
            "Question about the next steps"]),
    ]
    rep = _report(
        "hr", qs, t,
        "The candidate communicates clearly and honestly, and improved noticeably once pushed on motivation "
        "for the company. The first answers were generic; the strongest moment was the weakness answer, which "
        "was specific and showed self-awareness. Preparing concrete examples would lift most answers.",
        ["Clear, concise delivery", "Honest weakness with a real mitigation", "Improved after the follow-up"],
        ["Open with one concrete project and its result", "Research the company before the call",
         "Prepare several questions for the interviewer"],
        ["Write a 60-second 'about me' with one project result",
         "List three specific facts about the company and the role",
         "Prepare three questions to ask at the end"],
        "getting there",
    )
    return "hr", qs, t, rep


# ---------- session 2: behavioral (completed) ----------
def _behavioral(co, title):
    qs = [
        "Tell me about a time you owned a project from start to finish. What was the outcome?",
        "Describe a disagreement with a teammate about a technical decision. How did you resolve it?",
        "Tell me about something you built that failed or did not work. What did you learn?",
        "Give an example of learning a new tool or domain quickly to deliver something.",
        "Tell me about a time you explained a complex technical idea to a non-technical person.",
    ]
    t = [
        _q(0, qs[0]),
        _a(0,
           "In my final year I built a job-search tool. The goal was to rank postings against my resume. I "
           "designed the data model, wrote the API and the React frontend, and added an evaluation with 19 "
           "labeled queries. Ranking quality (NDCG@10) went from 0.84 to 0.88 on my development queries.",
           8,
           "A strong STAR answer: situation and task are brief, the actions are clearly yours, and the result "
           "is measured. Add one sentence on what you would do differently.",
           ["Clear ownership", "Measurable result"],
           ["no reflection"],
           ["Situation and goal in one sentence", "The decisions you personally made",
            "Measured result", "One lesson learned"]),
        _q(1, qs[1]),
        _a(1,
           "We disagreed on whether to use a database or flat files. I thought about it and we ended up with "
           "the database because it was better.",
           4,
           "This is vague: there is no description of the situation, what each side argued, or how the decision "
           "was made. 'Because it was better' is not a reason, and your own role in the resolution is unclear.",
           ["Reached a decision"],
           ["vague situation", "no reasoning shown", "missing result"],
           ["The context and what was at stake", "Each position and why",
            "How you reached agreement (data, prototype)", "The result"]),
        _fu(1, "What evidence did you use to decide, and what was your role in getting agreement?"),
        _a(1,
           "I wrote a small benchmark with 10,000 rows. Queries on flat files took about 40 times longer, and I "
           "showed the numbers in a short meeting. My teammate agreed once he saw the results.",
           7,
           "Much better: a benchmark plus a clear result is persuasive and shows you resolve disagreements with "
           "evidence. Mention the teammate's valid concern too, to show you listened.",
           ["Used data to decide", "Collaborative resolution"],
           ["no reflection"]),
        _q(2, qs[2]),
        _a(2,
           "My first search ranking blended keyword and semantic scores with fixed weights, and it did badly on "
           "common words like 'early jobs'. I measured it, saw the gap, and added an adaptive weighting so rare "
           "terms trust keywords and common terms trust embeddings. I now check changes against labeled "
           "queries before shipping.",
           8,
           "A good failure story: it names a real problem, shows how you measured it and describes a change in "
           "your process. Keep the failure itself shorter and spend more time on the lesson.",
           ["Owned the failure", "Changed process afterwards"],
           ["long setup"],
           ["What failed and its impact", "How you diagnosed it", "The fix", "What you do differently now"]),
        _skip(3, qs[3]),
    ]
    rep = _report(
        "behavioral", qs, t,
        "Answers are strongest when they combine a clear action with a measured result, as in the project "
        "ownership and failure stories. The disagreement answer started vague and only became convincing "
        "after the follow-up. Leading with the reasoning, not the conclusion, would fix that.",
        ["Measured results", "Owns failures and describes process changes", "Uses evidence to resolve conflict"],
        ["State the reasoning before the conclusion", "Add a short lesson learned to every story",
         "Keep the situation setup to one or two sentences"],
        ["Rewrite the disagreement story using STAR with the benchmark upfront",
         "Prepare one story each for learning fast and explaining to non-technical people",
         "Time yourself: every story under two minutes"],
        "getting there",
    )
    return "behavioral", qs, t, rep


# ---------- session 3: technical (in progress, so visitors can answer) ----------
def _technical(co, title):
    qs = [
        "Explain how retrieval-augmented generation works and where it tends to fail.",
        "How would you design a FastAPI endpoint that calls an LLM and still handles timeouts, retries and rate limits?",
        "What is the difference between keyword search and embedding-based search, and when would you combine them?",
        "Write a SQL query for the top 3 customers by revenue in each region. How would you make it fast on a large table?",
        "How would you evaluate whether a retrieval or ranking system is actually getting better?",
    ]
    t = [
        _q(0, qs[0]),
        _a(0,
           "RAG retrieves relevant documents with embeddings and adds them to the prompt so the model answers "
           "from them instead of from memory. It fails when retrieval returns the wrong chunks, when chunks are "
           "cut badly, or when the model ignores the context.",
           7,
           "Correct and well organized. Missing: how you would detect those failures (retrieval metrics, "
           "grounding checks) and the cost of long contexts.",
           ["Correct core idea", "Names real failure modes"],
           ["no mitigation", "no evaluation"],
           ["Define RAG in one sentence", "Walk through retrieve, augment, generate",
            "Failure modes and how to detect them"]),
        _q(1, qs[1]),
        _a(1,
           "I would add a timeout on the request, retry failed calls immediately up to 5 times, and return an "
           "error if it still fails.",
           5,
           "Timeouts and a retry cap are good, but retrying immediately is risky: during rate limiting it "
           "multiplies load. Use exponential backoff with jitter, retry only on transient errors (429, 5xx) and "
           "consider a queue or a cache for repeated prompts.",
           ["Mentions timeouts and a retry cap"],
           ["no backoff", "no error classification"],
           ["Timeout and retry policy", "Backoff with jitter on 429/5xx only",
            "Fallbacks: cache or queue", "Logging and metrics"]),
        _fu(1, "What would you change so that retries don't make a rate-limit problem worse?"),
        _a(1,
           "I would wait longer between retries, doubling each time, add some randomness, and only retry on "
           "429 and server errors, not on bad requests.",
           8,
           "Exactly the fix: exponential backoff, jitter and retrying only transient errors.",
           ["Correct backoff strategy", "Distinguishes error types"],
           []),
    ]
    return "technical", qs, t, None


def seed_interviews(s) -> None:
    """Add three sessions, one per sample application (ids in insertion order)."""
    s.flush()
    apps = s.query(Application).order_by(Application.id).limit(3).all()
    if len(apps) < 3:
        print("WARNING: fewer than 3 sample applications; interview sessions not seeded.")
        return
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for k, (app, build) in enumerate(zip(apps, (_hr, _behavioral, _technical))):
        itype, qs, transcript, report = build(app.job.company, app.job.title)
        when = now - timedelta(days=3 - k)
        s.add(InterviewSession(
            application_id=app.id, interview_type=itype,
            questions=json.dumps(qs), transcript=json.dumps(transcript),
            evaluation=json.dumps(report) if report else None,
            status="completed" if report else "in_progress",
            created_at=when, updated_at=when,
        ))
        print(f"Seeded {itype} interview for {app.job.company} - {app.job.title}")
