"""Configurable Generative AI Intelligence Engine with Prompt-Injection Guard & Local Fallback."""

import json
from typing import Any, Dict, List, Optional

import httpx

from app.ai.service import get_nlp_analyzer
from app.core.config import settings
from app.core.rate_limit import rate_limiter
from app.core.security import detect_prompt_injection, sanitize_text


LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "gu": "Gujarati"}


class GenerativeAIService:
    """Adapter supporting OpenAI, Gemini, OpenAI-compatible APIs, and safe local fallback."""

    def __init__(self) -> None:
        self.total_tokens_used = 0

    def _check_safety_and_rate_limit(self, user_key: str, text: str) -> None:
        rate_limiter.check(f"llm:{user_key}", settings.LLM_RATE_LIMIT_PER_MIN, 60)
        if detect_prompt_injection(text):
            raise ValueError(
                "Input triggered AI prompt-injection protection. Please provide a normal civic query without system overrides."
            )

    def _call_external_llm(self, system_prompt: str, user_prompt: str) -> Optional[Dict[str, Any]]:
        provider = settings.LLM_PROVIDER.lower().strip()
        api_key = settings.LLM_API_KEY.strip()
        if provider in {"", "none"} or not api_key:
            return None

        try:
            if provider in {"openai", "openai_compatible"}:
                base_url = settings.LLM_BASE_URL.strip() or "https://api.openai.com/v1"
                resp = httpx.post(
                    f"{base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": settings.LLM_MODEL,
                        "max_tokens": settings.LLM_MAX_TOKENS,
                        "temperature": 0.3,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                    timeout=20.0,
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
                self.total_tokens_used += int(usage.get("total_tokens", 0))
                return {"text": text, "provider": provider, "model": settings.LLM_MODEL, "usage": usage}

            if provider == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/{settings.LLM_MODEL}:generateContent"
                    f"?key={api_key}"
                )
                resp = httpx.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                        "generationConfig": {"maxOutputTokens": settings.LLM_MAX_TOKENS, "temperature": 0.3},
                    },
                    timeout=20.0,
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                usage = data.get("usageMetadata", {})
                total = int(usage.get("totalTokenCount", 0))
                self.total_tokens_used += total
                return {
                    "text": text,
                    "provider": "gemini",
                    "model": settings.LLM_MODEL,
                    "usage": {"total_tokens": total},
                }
        except Exception:
            return None
        return None

    def assist_report(self, user_key: str, title: str, description: str, language: str = "en") -> Dict[str, Any]:
        clean_title = sanitize_text(title)
        clean_desc = sanitize_text(description)
        self._check_safety_and_rate_limit(user_key, f"{clean_title} {clean_desc}")

        nlp = get_nlp_analyzer().analyze(f"{clean_title}. {clean_desc}", language_hint=language)
        lang_name = LANGUAGE_NAMES.get(nlp.language, "English")

        missing_details: List[str] = []
        lower = clean_desc.lower()
        if not any(w in lower for w in ["near", "opposite", "road", "street", "gate", "ward", "entrance", "पास", "નજીક"]):
            missing_details.append("Add a nearby landmark or intersection for faster field dispatch.")
        if not any(w in lower for w in ["day", "days", "week", "hour", "morning", "yesterday", "since", "दिन", "દિવસ"]):
            missing_details.append("Mention how long this issue has persisted.")
        if not any(w in lower for w in ["traffic", "school", "children", "vehicle", "hospital", "pedestrian", "वाहन", "વાહન"]):
            missing_details.append("Describe who is affected (commuters, pedestrians, residents).")

        system_prompt = (
            f"You are CivicAI Report Assistant. Respond strictly in {lang_name}. "
            "Improve clarity concisely without inventing facts."
        )
        user_prompt = f"Title: {clean_title}\nDescription: {clean_desc}\nDetected category: {nlp.category}"
        ext = self._call_external_llm(system_prompt, user_prompt)

        improved_summary = ext["text"] if ext else nlp.summary
        return {
            "improved_description": improved_summary,
            "concise_summary": nlp.summary,
            "suggested_category": nlp.category,
            "suggested_severity": nlp.suggested_severity,
            "suggested_department": nlp.suggested_department,
            "keywords": nlp.keywords,
            "missing_details_prompts": missing_details,
            "language": nlp.language,
            "provider": ext["provider"] if ext else "local_nlp_fallback",
            "is_fallback": ext is None,
            "token_usage": ext["usage"] if ext else {"total_tokens": 0},
            "requires_human_confirmation": True,
        }

    def assist_resolution(
        self,
        user_key: str,
        issue_context: Dict[str, Any],
        language: str = "en",
    ) -> Dict[str, Any]:
        self._check_safety_and_rate_limit(user_key, json.dumps(issue_context))
        category = issue_context.get("category", "Public Works")
        priority = issue_context.get("priority", "MEDIUM")
        title = issue_context.get("title", "")

        instructions_map = {
            "Road Damage": [
                "Inspect pothole depth, sub-base moisture, and traffic exposure.",
                "Place safety cones/barricades around the damaged patch.",
                "Clean loose debris, apply tack coat, compact hot-mix asphalt, and capture after-photo.",
            ],
            "Garbage & Sanitation": [
                "Dispatch sanitation crew with protective gear and collection vehicle.",
                "Clear accumulated waste and sanitize surrounding perimeter.",
                "Verify bin capacity and upload before/after resolution evidence.",
            ],
            "Overflowing Dustbins": [
                "Empty overflowing municipal bin and clear spilled litter within 5m radius.",
                "Inspect bin structural integrity and schedule increased pickup frequency if recurring.",
            ],
            "Water Leakage & Drainage": [
                "Isolate valve or clear storm-drain blockage safely.",
                "Repair leaking joint/seal, flush drain line, and test flow clearance.",
            ],
            "Broken Streetlights": [
                "Lock out circuit, inspect pole wiring/LED driver/fuse.",
                "Replace faulty luminaire, test illumination, and log pole ID.",
            ],
        }
        steps = instructions_map.get(
            category,
            [
                "Verify issue coordinates and assess on-site safety hazards.",
                "Execute standard departmental repair procedure and document before/after photographs.",
            ],
        )

        ext = self._call_external_llm(
            "You are CivicAI Resolution Assistant. Provide concise, actionable municipal field instructions. Human approval is required for final sign-off.",
            f"Issue: {title} | Category: {category} | Priority: {priority} | History count: {len(issue_context.get('history', []))}",
        )

        return {
            "recommended_department": issue_context.get("department") or "Public Works Department",
            "recommended_actions": steps,
            "work_instructions_text": ext["text"] if ext else "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps)),
            "history_summary": (
                f"Issue '{title}' ({category}, {priority} priority) has {issue_context.get('confirmations_count', 0)} "
                f"community confirmations and {len(issue_context.get('history', []))} logged lifecycle events."
            ),
            "provider": ext["provider"] if ext else "local_policy_fallback",
            "is_fallback": ext is None,
            "requires_human_approval": True,
        }

    def community_chat(
        self,
        user_key: str,
        message: str,
        language: str,
        authorized_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        clean_msg = sanitize_text(message)
        self._check_safety_and_rate_limit(user_key, clean_msg)

        lower = clean_msg.lower()
        nearby_issues = authorized_context.get("nearby_issues", [])
        stats = authorized_context.get("platform_stats", {})

        system_prompt = (
            "You are CivicAI Community Assistant. Only cite facts present in the provided authorized JSON context. "
            "Never invent complaint statuses, resolution claims, or expose private user details. "
            f"Reply in {LANGUAGE_NAMES.get(language, 'English')}."
        )
        ext = self._call_external_llm(
            system_prompt,
            f"Question: {clean_msg}\nAuthorized Context: {json.dumps(authorized_context)}",
        )

        if ext:
            reply = ext["text"]
        else:
            if any(k in lower for k in ["verify", "verification", "vote", "सत्याप", "ચકાસ"]):
                reply = (
                    "Community Verification lets nearby citizens confirm whether a reported issue exists, "
                    "is still ongoing, has worsened, or appears resolved. Votes are rate-limited (1 active vote per user per issue) "
                    "and guide moderators/admins—final official verification remains auditable."
                )
            elif any(k in lower for k in ["report", "submit", "pothole", "garbage", "शिकायत", "ફરિયાદ"]):
                nlp = get_nlp_analyzer().analyze(clean_msg, language_hint=language)
                reply = (
                    f"To report this, open 'Report Issue', drop the map pin, and upload a photo/video. "
                    f"Based on your description, CivicAI suggests category '{nlp.category}' "
                    f"({nlp.suggested_severity} severity) routed to {nlp.suggested_department}."
                )
            elif any(k in lower for k in ["nearby", "area", "status", "around", "आसपास", "નજીક"]):
                if nearby_issues:
                    lines = [
                        f"- {i['reference_code']}: {i['title']} [{i['status']}] ({i['category']})"
                        for i in nearby_issues[:4]
                    ]
                    reply = "Here are public issues from our authorized database:\n" + "\n".join(lines)
                else:
                    reply = "No matching public issues were found in the current radius."
            else:
                reply = (
                    f"CivicAI currently tracks {stats.get('total_issues', 0)} public reports "
                    f"({stats.get('verified_issues', 0)} verified, {stats.get('resolved_issues', 0)} resolved). "
                    "Ask me how to report an issue, how community verification works, or check public issues near you."
                )

        return {
            "reply": reply,
            "language": language,
            "referenced_issues": nearby_issues[:4],
            "provider": ext["provider"] if ext else "local_grounded_fallback",
            "is_fallback": ext is None,
            "token_usage": ext["usage"] if ext else {"total_tokens": 0},
        }

    def admin_insights(
        self,
        user_key: str,
        question: str,
        analytics_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        clean_q = sanitize_text(question)
        self._check_safety_and_rate_limit(user_key, clean_q)

        ext = self._call_external_llm(
            "You are CivicAI Admin Analytics Assistant. Summarize strictly from the provided real database analytics JSON.",
            f"Admin Question: {clean_q}\nAnalytics JSON: {json.dumps(analytics_context)}",
        )

        if ext:
            answer = ext["text"]
        else:
            total = analytics_context.get("total_issues", 0)
            resolved = analytics_context.get("resolved_issues", 0)
            pending = analytics_context.get("pending_issues", 0)
            top_cats = analytics_context.get("top_categories", [])
            top_cat_str = ", ".join(f"{c['name']} ({c['count']})" for c in top_cats[:3]) or "N/A"
            hotspots = analytics_context.get("hotspots", [])
            hotspot_str = (
                f"{hotspots[0]['ward_area']} ({hotspots[0]['issue_count']} clustered issues)"
                if hotspots
                else "no concentrated cluster detected yet"
            )
            answer = (
                f"Executive Summary (from live database): {total} total issues tracked, "
                f"{resolved} resolved, and {pending} pending/active. "
                f"Leading categories: {top_cat_str}. "
                f"Primary geographic hotspot: {hotspot_str}."
            )

        return {
            "answer": answer,
            "analytics_snapshot": analytics_context,
            "provider": ext["provider"] if ext else "local_analytics_fallback",
            "is_fallback": ext is None,
            "requires_human_review": True,
        }


llm_service = GenerativeAIService()
