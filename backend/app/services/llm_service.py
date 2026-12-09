import json
import logging
import os
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class LLMReviewRequest(BaseModel):
    session_id: str
    session_code: str
    session_name: str
    exam_question: Optional[str] = None
    student_id: str
    roll_number: str
    student_name: str
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    ml_predicted_label: Optional[str] = None
    indicators: List[Dict[str, Any]] = Field(default_factory=list)
    features: Dict[str, Any] = Field(default_factory=dict)
    timeline_summary: List[Dict[str, Any]] = Field(default_factory=list)
    application_events: List[Dict[str, Any]] = Field(default_factory=list)
    browser_events: List[Dict[str, Any]] = Field(default_factory=list)
    clipboard_events: List[Dict[str, Any]] = Field(default_factory=list)
    file_events: List[Dict[str, Any]] = Field(default_factory=list)
    blocked_app_events: List[Dict[str, Any]] = Field(default_factory=list)
    blocked_site_events: List[Dict[str, Any]] = Field(default_factory=list)


class LLMReviewResponse(BaseModel):
    session_id: str
    student_id: str
    exam_question: Optional[str] = None
    assessment: str
    observations: List[str] = Field(default_factory=list)
    relevant_events: List[Dict[str, Any]] = Field(default_factory=list)
    potential_concerns: List[str] = Field(default_factory=list)
    alternative_explanations: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    evidence_summary: Dict[str, Any] = Field(default_factory=dict)
    requires_staff_review: bool = True
    confidence: Optional[float] = Field(default=None, ge=0, le=1)
    provider: str = "local_rules"
    model: str = "evidence-review-v2"
    uncertainty: str = ""
    recommended_action: str = ""


class LLMDecisionSupportService:
    """Secondary Decision-Support Service generating objective, evidence-based behavioral assessment for faculty proctors."""

    @staticmethod
    def provider_events(events):
        return [{"event_id": event.get("event_id"), "timestamp": event.get("timestamp"), "event_type": event.get("event_type")}
                for event in events]

    def build_verification_prompt(self, req: LLMReviewRequest) -> str:
        """Construct the standardized structured secondary evidence evaluation prompt."""
        return f"""ROLE:
You are a secondary evidence-analysis assistant for an academic examination monitoring system.

EXAM QUESTION:
{req.exam_question or 'No specific lab question was entered by faculty for this session.'}

EXAM SESSION:
Current examination

STUDENT:
Candidate under review

BEHAVIORAL TIMELINE (Chronological):
{json.dumps(self.provider_events(req.timeline_summary), indent=2)}

APPLICATION EVENTS:
{json.dumps(self.provider_events(req.application_events), indent=2)}

BROWSER EVENTS:
{json.dumps(self.provider_events(req.browser_events), indent=2)}

CLIPBOARD EVENTS:
{json.dumps(self.provider_events(req.clipboard_events), indent=2)}

FILE EVENTS:
{json.dumps(self.provider_events(req.file_events), indent=2)}

BLOCKED APPLICATION EVENTS:
{json.dumps(self.provider_events(req.blocked_app_events[:30]), indent=2)}

BLOCKED WEBSITE EVENTS:
{json.dumps(self.provider_events(req.blocked_site_events[:30]), indent=2)}

RULE ENGINE RESULTS:
{json.dumps(req.indicators, indent=2)}

ML RISK RESULT:
Score: {req.risk_score if req.risk_score is not None else "unavailable"} ({req.risk_level}) | Predicted Pattern: {req.ml_predicted_label}

TASK:
Analyze whether the observed behavioral evidence is consistent with the expected activity for completing the provided examination question.

Identify:
1. Relevant behavioral observations
2. Events that require staff attention
3. Evidence that is potentially inconsistent with the examination task
4. Evidence that may have an alternative explanation
5. Missing evidence / limitations
6. A concise secondary assessment for staff review

Do not claim that cheating occurred solely from one event.
Do not invent missing evidence.
Clearly distinguish observed evidence from interpretation.
"""

    def generate_review(self, req: LLMReviewRequest) -> LLMReviewResponse:
        """Analyze session behavioral evidence without circular reasoning or automated accusations."""
        
        # Build prompt
        prompt = self.build_verification_prompt(req)
        logger.info("Constructed structured LLM review prompt for student %s in session %s (Length: %d chars)", req.student_id, req.session_id, len(prompt))

        # Check for external LLM API (Gemini or OpenAI)
        gemini_api_key = os.environ.get("GEMINI_API_KEY")
        if gemini_api_key and os.environ.get("ALLOW_EXTERNAL_AI_REVIEW") == "true":
            try:
                review_from_api = self._call_gemini_api(prompt, gemini_api_key, req)
                if review_from_api:
                    return review_from_api
            except Exception as e:
                logger.warning("External review unavailable (%s). Using local analysis.", type(e).__name__)

        # Evidence-grounded behavioral reasoning engine
        return self._generate_evidence_grounded_review(req)

    def _call_gemini_api(self, prompt: str, api_key: str, req: LLMReviewRequest) -> Optional[LLMReviewResponse]:
        """Call Gemini API with structured JSON output formatting."""
        model = os.environ["GEMINI_MODEL"]
        if not model or any(not (c.isascii() and (c.isalnum() or c in "-_.")) for c in model):
            raise ValueError("Invalid GEMINI_MODEL identifier")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        schema_desc = """
Return a valid JSON object matching this schema:
{
  "assessment": "string",
  "observations": ["string"],
  "relevant_events": [{"event_id": "copy the supplied event_id", "event": "string", "significance": "string"}],
  "potential_concerns": ["string"],
  "alternative_explanations": ["string"],
  "limitations": ["string"],
  "evidence_summary": {"rapid_copy_pastes": 0, "blocked_attempts": 0},
  "requires_staff_review": true,
  "confidence": 0.85,
  "uncertainty": "string",
  "recommended_action": "string"
}
"""
        payload = {
            "contents": [{"parts": [{"text": f"{prompt}\n\n{schema_desc}"}]}],
            "generationConfig": {"response_mime_type": "application/json"}
        }
        data = json.dumps(payload).encode("utf-8")
        req_obj = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": api_key}, method="POST")
        with urllib.request.urlopen(req_obj, timeout=12.0) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            text = resp_data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            return LLMReviewResponse(
                session_id=req.session_id,
                student_id=req.student_id,
                exam_question=req.exam_question,
                assessment=parsed.get("assessment", ""),
                observations=parsed.get("observations", []),
                relevant_events=parsed.get("relevant_events", []),
                potential_concerns=parsed.get("potential_concerns", []),
                alternative_explanations=parsed.get("alternative_explanations", []),
                limitations=parsed.get("limitations", []),
                evidence_summary=parsed.get("evidence_summary", {}),
                requires_staff_review=bool(parsed.get("requires_staff_review", True)),
                confidence=parsed.get("confidence"),
                provider="gemini",
                model=resp_data.get("modelVersion") or model,
                uncertainty=parsed.get("uncertainty", ""),
                recommended_action=parsed.get("recommended_action", ""),
            )

    def _generate_evidence_grounded_review(self, req: LLMReviewRequest) -> LLMReviewResponse:
        """Thoroughly evaluate student's telemetry evidence in context of the lab question."""
        indicators_count = len(req.indicators)
        rapid_cp = req.features.get("rapid_copy_paste_count", 0)
        switches = req.features.get("context_switch_count", 0)
        searches = req.features.get("search_count", 0)
        blocked_apps = len(req.blocked_app_events)
        blocked_sites = len(req.blocked_site_events)

        observations: List[str] = []
        potential_concerns: List[str] = []
        alternative_explanations: List[str] = []
        relevant_events: List[Dict[str, Any]] = []

        # Question grounding
        question_text = req.exam_question or "General lab task"
        observations.append(f"Examination Task: '{question_text}'.")
        observations.append(f"Telemetry features: {rapid_cp} rapid copy/paste events, {switches} context switches, {searches} external queries recorded.")

        if blocked_apps > 0:
            app_names = [e.get("data", {}).get("application", "prohibited application") for e in req.blocked_app_events]
            potential_concerns.append(f"Attempted execution of restricted process ({', '.join(set(app_names))}) during examination session.")
            for e in req.blocked_app_events:
                relevant_events.append({
                    "event_id": e.get("event_id"),
                    "timestamp": e.get("timestamp", ""),
                    "event": f"Blocked application launched: {e.get('data', {}).get('application')}",
                    "significance": "Recorded detection of a process listed in the exam policy.",
                })

        if blocked_sites > 0:
            site_names = [e.get("data", {}).get("domain", "prohibited website") for e in req.blocked_site_events]
            potential_concerns.append(f"Attempted navigation to restricted domain ({', '.join(set(site_names))}) during session.")
            for e in req.blocked_site_events:
                relevant_events.append({
                    "event_id": e.get("event_id"),
                    "timestamp": e.get("timestamp", ""),
                    "event": f"Blocked domain accessed: {e.get('data', {}).get('domain')}",
                    "significance": "Navigation to restricted web resource during examination window.",
                })

        if rapid_cp > 0:
            potential_concerns.append(f"Recorded {rapid_cp} rapid copy-to-paste occurrences with latency under 3 seconds.")
            alternative_explanations.append("Rapid paste operations may be attributable to candidate duplicating boilerplate template structures or copying compiler error messages.")

        if searches > 0:
            observations.append(f"Candidate performed {searches} search queries.")
            alternative_explanations.append("Searches may represent standard API syntax references, library function signatures, or algorithm documentation checks.")

        if not alternative_explanations:
            alternative_explanations.append("The sampled telemetry may omit activities or relevant context.")

        # Determine assessment narrative
        if (req.risk_score is not None and req.risk_score >= 0.70) or indicators_count >= 2 or blocked_apps > 0 or blocked_sites > 0:
            requires_staff_review = True
            assessment = (
                f"Elevated behavioral signals detected for candidate {req.student_name} ({req.roll_number}) "
                f"while attempting task: '{question_text}'. Observed activity includes {indicators_count} rule indicator triggers, "
                f"{rapid_cp} rapid copy-paste actions, {blocked_apps} blocked process attempts, and {blocked_sites} restricted domain hits. "
                f"ML prediction: {req.ml_predicted_label or 'unavailable'}."
            )
            uncertainty = "Telemetry captures client interaction cadence and external process hooks, but does not capture student intent or external hardware."
            recommended_action = "Conduct manual faculty code diff audit and correlate student submission timeline against timestamped clipboard and search logs."
        elif (req.risk_score is not None and req.risk_score >= 0.35) or indicators_count == 1:
            requires_staff_review = True
            assessment = (
                f"Moderate behavioral variance recorded for candidate {req.student_name} ({req.roll_number}) "
                f"during session '{req.session_name}'. Minor increase in window switching ({switches}) or reference lookups ({searches})."
            )
            uncertainty = "Low signal noise; behavioral variance is largely consistent with legitimate problem solving."
            recommended_action = "Routine faculty review. Corroborate code structure with standard laboratory expectations."
        else:
            requires_staff_review = True
            assessment = (
                "The supplied evidence contains no elevated rule findings. Capture coverage and any other evidence require staff review."
            )
            uncertainty = "No anomalous behavioral indicators identified."
            recommended_action = "Review the evidence coverage before recording a staff decision."

        limitations = [
            "Local telemetry does not observe physical room environment or secondary mobile device usage.",
            "Clipboard evidence in this review is limited to metadata.",
            "Final integrity evaluation is strictly reserved for authorized academic staff.",
        ]

        evidence_summary = {
            "exam_question": question_text,
            "total_events_analyzed": len(req.timeline_summary),
            "risk_score": req.risk_score,
            "risk_level": req.risk_level,
            "ml_predicted_label": req.ml_predicted_label,
            "indicators_triggered": [ind.get("type") for ind in req.indicators],
            "rules_triggered_count": len(req.indicators),
            "rapid_copy_paste_count": rapid_cp,
            "context_switches": switches,
            "search_queries_count": searches,
            "blocked_app_attempts": blocked_apps,
            "blocked_application_violations": blocked_apps,
            "blocked_site_attempts": blocked_sites,
            "blocked_website_violations": blocked_sites,
        }

        return LLMReviewResponse(
            session_id=req.session_id,
            student_id=req.student_id,
            exam_question=question_text,
            assessment=assessment,
            observations=observations,
            relevant_events=relevant_events,
            potential_concerns=potential_concerns,
            alternative_explanations=alternative_explanations,
            limitations=limitations,
            evidence_summary=evidence_summary,
            requires_staff_review=requires_staff_review,
            uncertainty=uncertainty,
            recommended_action=recommended_action,
        )


default_llm_service = LLMDecisionSupportService()



def serialize_review(row):
    from services.exam_session_service import as_utc

    evidence = row.evidence or {}
    return {
        "review_id": row.review_id, "session_id": row.exam_session_id, "student_id": row.student_id,
        "exam_question": evidence.get("exam_question"),
        "assessment": row.assessment, "observations": evidence.get("observations", []),
        "relevant_events": evidence.get("relevant_events", []),
        "potential_concerns": evidence.get("potential_concerns", []),
        "alternative_explanations": row.alternative_explanations.splitlines(),
        "limitations": evidence.get("limitations", []), "evidence_summary": evidence.get("evidence_summary", {}),
        "requires_staff_review": evidence.get("requires_staff_review", True),
        "confidence": row.confidence, "uncertainty": row.uncertainty,
        "recommended_action": row.recommended_action, "created_at": as_utc(row.created_at).isoformat(),
        "provenance": evidence.get("provenance"), "analysis_snapshot": evidence.get("analysis_snapshot"),
    }


def serialize_staff_decision(row):
    from services.exam_session_service import as_utc

    return {"decision_id": row.log_id, "created_at": as_utc(row.timestamp).isoformat(),
            "author_id": row.actor_id, **(row.details or {})}
