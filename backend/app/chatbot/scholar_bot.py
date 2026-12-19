import json
from typing import Optional
from app.core.config import settings
from app.db.models import Scholarship, StudentProfile, DocumentVerification

try:
    from google import genai
    _HAS_GENAI = True
except Exception:
    _HAS_GENAI = False


def _build_grounded_context(
    scholarships: list[Scholarship],
    profile: Optional[StudentProfile],
    eligibility_summary: Optional[dict],
    docs: list[DocumentVerification],
    use_profile: bool,
) -> str:
    sch_lines = [
        f"- {s.name} ({s.organization}) | Category: {s.category_type} | Amount: {s.amount} | State: {s.state_eligibility} | Min%: {s.min_percentage} | MaxIncome: {s.max_income} | Deadline: {s.last_date} | Docs: {s.required_documents}"
        for s in scholarships[:18]
    ]
    ctx = "VERIFIED SCHOLARAI CATALOG:\n" + "\n".join(sch_lines)

    if use_profile and profile:
        ctx += (
            f"\n\nSTUDENT PROFILE (CONSENTED):\n"
            f"Name: {profile.full_name}, State: {profile.state}, Category: {profile.category}, "
            f"Income: {profile.family_annual_income}, Level: {profile.education_level}, "
            f"Course: {profile.course_name}, Marks%: {profile.percentage_cgpa}, Institution: {profile.institution_type}."
        )
        if eligibility_summary:
            el_names = [e["scholarship"]["name"] + f" ({e['match_score']}%)" for e in eligibility_summary.get("eligible", [])[:5]]
            pos_names = [e["scholarship"]["name"] + f" ({e['match_score']}%)" for e in eligibility_summary.get("possibly_eligible", [])[:5]]
            ctx += f"\nELIGIBLE MATCHES: {', '.join(el_names) or 'None'}"
            ctx += f"\nPOSSIBLY ELIGIBLE: {', '.join(pos_names) or 'None'}"

        if docs:
            doc_lines = [f"{d.document_label}: {d.status} ({'; '.join(json.loads(d.issues_json)[:2])})" for d in docs[:5]]
            ctx += "\nRECENT DOCUMENT SCREENINGS:\n" + "\n".join(doc_lines)
    else:
        ctx += "\n\nSTUDENT PROFILE: Not shared (user disabled profile context)."

    return ctx


def _deterministic_scholarbot_reply(
    query: str,
    scholarships: list[Scholarship],
    profile: Optional[StudentProfile],
    eligibility_summary: Optional[dict],
    docs: list[DocumentVerification],
    use_profile: bool,
) -> str:
    q = query.lower()

    if any(k in q for k in ["eligible", "recommend", "which scholarship", "qualify", "match"]):
        if not use_profile or not eligibility_summary:
            top = ", ".join(s.name for s in scholarships[:4])
            return (
                f"To give personalized eligibility matches, please enable ScholarBot profile access and complete My Profile. "
                f"Meanwhile, top schemes in our verified catalog include: {top}."
            )
        el = eligibility_summary.get("eligible", [])
        pos = eligibility_summary.get("possibly_eligible", [])
        lines = []
        if el:
            lines.append("Based on your consented profile, your strongest **Eligible** matches are:")
            for item in el[:4]:
                s = item["scholarship"]
                lines.append(f"• {s['name']} — {item['match_score']}% match ({s['amount']}, due {s['last_date']})")
        if pos:
            lines.append("\n**Possibly Eligible (Needs Verification):**")
            for item in pos[:2]:
                s = item["scholarship"]
                lines.append(f"• {s['name']} — {item['match_score']}% match (Missing: {'; '.join(item['missing_criteria'][:1])})")
        lines.append("\nNote: An Eligibility Match Score indicates criteria fit, not guaranteed selection.")
        return "\n".join(lines)

    if any(k in q for k in ["not eligible", "why", "rejected", "missing"]):
        if use_profile and eligibility_summary:
            not_el = eligibility_summary.get("not_eligible", [])
            if not_el:
                sample = not_el[:3]
                details = "\n".join(
                    f"• {x['scholarship']['name']}: {'; '.join(x['missing_criteria'][:2])}"
                    for x in sample
                )
                return f"Schemes marked **Not Eligible** missed one or more mandatory criteria:\n{details}"
        return "Ineligibility usually occurs due to state domicile, family income limits, category restrictions, or minimum percentage cutoffs. Check the Missing Criteria card inside AI Recommendations for exact reasons."

    if any(k in q for k in ["document", "verification", "suspicious", "invalid", "unable", "upload"]):
        if use_profile and docs:
            latest = docs[0]
            issues = json.loads(latest.issues_json)
            return (
                f"Your latest screened document (**{latest.document_label}**) has status **{latest.status}**.\n"
                f"Findings: {'; '.join(issues)}\n\n"
                "Reminder: AI checks are preliminary quality & anomaly screenings — never a fraud accusation. If flagged Suspicious or Unable to Verify, click **Request Manual Verification** or upload a sharper PDF/image."
            )
        return (
            "Typical scholarship applications require: Income Certificate, Caste Certificate (if applicable), "
            "Latest Marks Card, Bonafide Certificate, DBT-seeded Bank Passbook, and Aadhaar-related supporting document where required."
        )

    if any(k in q for k in ["last date", "deadline", "when", "closing"]):
        upcoming = sorted(scholarships, key=lambda s: s.last_date)[:5]
        lines = ["Upcoming verified scholarship deadlines:"]
        for s in upcoming:
            lines.append(f"• {s.name}: **{s.last_date}** ({s.amount})")
        return "\n".join(lines)

    if any(k in q for k in ["apply", "correct", "how can i"]):
        return (
            "To apply cleanly:\n"
            "1. Complete My Profile (marks, income, state, category).\n"
            "2. Pre-screen your certificates in **Document Verification**.\n"
            "3. Open the scheme's **Official Link** from Discover or AI Recommendations.\n"
            "4. Record your submission Reference ID in **Application Tracker**.\n"
            "If you need to correct a submitted form, check the portal's 'Defect / Correction Window' before the nodal officer deadline."
        )

    # Search by keyword in scholarship names
    matched_sch = [s for s in scholarships if any(w in s.name.lower() for w in q.split() if len(w) > 3)]
    if matched_sch:
        s = matched_sch[0]
        return (
            f"**{s.name}** ({s.organization})\n"
            f"• Amount: {s.amount}\n"
            f"• Eligibility: {s.eligibility_criteria}\n"
            f"• Required Documents: {s.required_documents}\n"
            f"• Last Date: {s.last_date}\n"
            f"• Official Portal: {s.official_link}"
        )

    return (
        "I am ScholarBot! I can help you with:\n"
        "• Which scholarships you match with\n"
        "• Required documents & preliminary verification explanations\n"
        "• Upcoming deadlines & official application steps\n"
        "Try asking: 'Which scholarships am I eligible for?' or 'What are the upcoming deadlines?'"
    )


def generate_scholarbot_reply(
    *,
    query: str,
    scholarships: list[Scholarship],
    profile: Optional[StudentProfile],
    eligibility_summary: Optional[dict],
    docs: list[DocumentVerification],
    use_profile: bool,
) -> tuple[str, str]:
    context = _build_grounded_context(scholarships, profile, eligibility_summary, docs, use_profile)

    if settings.GEMINI_API_KEY and _HAS_GENAI:
        try:
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            prompt = (
                "You are ScholarBot, the official AI scholarship counselor for SCHOLARAI (India).\n"
                "Rules:\n"
                "1. Answer concisely and accurately using ONLY the verified catalog and consented profile context below.\n"
                "2. Never guarantee scholarship selection and never accuse a student of fraud.\n"
                "3. If profile context is not shared, explain politely that personalized matching needs profile consent.\n\n"
                f"{context}\n\n"
                f"Student Question: {query}"
            )
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
            )
            if response and response.text:
                return response.text.strip(), "gemini"
        except Exception:
            pass

    fallback = _deterministic_scholarbot_reply(
        query, scholarships, profile, eligibility_summary, docs, use_profile
    )
    return fallback, "verified-catalog"
