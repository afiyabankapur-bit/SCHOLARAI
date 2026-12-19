import json
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.db.models import Scholarship, StudentProfile


def _train_eligibility_rf() -> RandomForestClassifier:
    """
    Trains a lightweight Random Forest classifier on domain-representative
    student-scholarship alignment vectors for deterministic startup inference.
    Features: [marks_margin, income_ok, state_ok, category_ok, level_ok, course_ok, special_ok]
    """
    rng = np.random.default_rng(42)
    n = 1800
    marks_margin = rng.uniform(-25, 35, n)
    income_ok = rng.choice([0.0, 1.0], size=n, p=[0.25, 0.75])
    state_ok = rng.choice([0.0, 1.0], size=n, p=[0.2, 0.8])
    category_ok = rng.choice([0.0, 1.0], size=n, p=[0.2, 0.8])
    level_ok = rng.choice([0.0, 1.0], size=n, p=[0.22, 0.78])
    course_ok = rng.choice([0.0, 1.0], size=n, p=[0.18, 0.82])
    special_ok = rng.choice([0.0, 1.0], size=n, p=[0.12, 0.88])

    X = np.column_stack(
        [marks_margin, income_ok, state_ok, category_ok, level_ok, course_ok, special_ok]
    )
    y = (
        (marks_margin >= -2.0)
        & (income_ok == 1.0)
        & (state_ok == 1.0)
        & (category_ok == 1.0)
        & (level_ok == 1.0)
        & (course_ok == 1.0)
        & (special_ok == 1.0)
    ).astype(int)

    clf = RandomForestClassifier(n_estimators=80, max_depth=7, random_state=42)
    clf.fit(X, y)
    return clf


_RF_MODEL = _train_eligibility_rf()


def _parse_csv(val: str) -> list[str]:
    return [v.strip() for v in (val or "").split(",") if v.strip()]


def evaluate_scholarship_eligibility(
    profile: StudentProfile, scholarships: list[Scholarship]
) -> dict:
    student_text = " ".join(
        filter(
            None,
            [
                profile.state,
                profile.category,
                profile.education_level,
                profile.course_name,
                profile.institution_type,
                profile.disability_status,
            ],
        )
    )

    corpus = [student_text] + [
        f"{s.name} {s.category_type} {s.state_eligibility} {s.allowed_categories} {s.education_level} {s.allowed_courses} {s.eligibility_criteria}"
        for s in scholarships
    ]
    tfidf_scores = np.zeros(len(scholarships))
    try:
        vec = TfidfVectorizer(stop_words="english")
        mat = vec.fit_transform(corpus)
        sims = cosine_similarity(mat[0:1], mat[1:]).flatten()
        tfidf_scores = sims
    except Exception:
        pass

    eligible = []
    possibly_eligible = []
    not_eligible = []

    student_pct = profile.percentage_cgpa
    student_income = profile.family_annual_income
    student_state = (profile.state or "").strip()
    student_cat = (profile.category or "").strip()
    student_level = (profile.education_level or "").strip()
    student_course = (profile.course_name or "").strip()
    student_gender = (profile.gender or "").strip()
    student_disability = (profile.disability_status or "None").strip()
    student_inst = (profile.institution_type or "").strip()

    for idx, sch in enumerate(scholarships):
        matched: list[str] = []
        missing: list[str] = []
        hard_fail = False
        needs_verification = False

        # 1. Academic marks check
        if sch.min_percentage and sch.min_percentage > 0:
            if student_pct is None:
                needs_verification = True
                missing.append(f"Minimum {sch.min_percentage}% marks required (profile percentage not provided)")
                marks_margin = 0.0
            elif student_pct >= sch.min_percentage:
                matched.append(f"Academic score ({student_pct}%) meets minimum {sch.min_percentage}% requirement")
                marks_margin = float(student_pct - sch.min_percentage)
            elif student_pct >= sch.min_percentage - 3.0:
                needs_verification = True
                missing.append(f"Score ({student_pct}%) is close to {sch.min_percentage}% cutoff — verify board percentile")
                marks_margin = float(student_pct - sch.min_percentage)
            else:
                hard_fail = True
                missing.append(f"Minimum {sch.min_percentage}% required (profile has {student_pct}%)")
                marks_margin = float(student_pct - sch.min_percentage)
        else:
            matched.append("No strict minimum percentage threshold")
            marks_margin = 10.0

        # 2. Family annual income check
        if sch.max_income and sch.max_income > 0:
            if student_income is None:
                needs_verification = True
                missing.append(f"Family annual income ≤ ₹{int(sch.max_income):,} required (not filled in profile)")
                income_ok = 0.5
            elif student_income <= sch.max_income:
                matched.append(f"Family income (₹{int(student_income):,}) within ₹{int(sch.max_income):,} ceiling")
                income_ok = 1.0
            else:
                hard_fail = True
                missing.append(f"Family income (₹{int(student_income):,}) exceeds ₹{int(sch.max_income):,} limit")
                income_ok = 0.0
        else:
            matched.append("No family income ceiling")
            income_ok = 1.0

        # 3. State domicile check
        if sch.state_eligibility == "All India" or sch.state_eligibility.lower() == student_state.lower():
            matched.append(f"State eligibility matched ({sch.state_eligibility})")
            state_ok = 1.0
        else:
            hard_fail = True
            missing.append(f"Restricted to {sch.state_eligibility} domicile (profile state: {student_state or 'Unset'})")
            state_ok = 0.0

        # 4. Category check
        allowed_cats = _parse_csv(sch.allowed_categories)
        if "All" in allowed_cats or any(c.lower() == student_cat.lower() for c in allowed_cats):
            matched.append(f"Student category ({student_cat}) eligible")
            category_ok = 1.0
        else:
            hard_fail = True
            missing.append(f"Restricted to {sch.allowed_categories} (profile category: {student_cat})")
            category_ok = 0.0

        # 5. Education level check
        allowed_levels = _parse_csv(sch.education_level)
        if "All" in allowed_levels or not student_level or any(
            student_level.lower() in lvl.lower() or lvl.lower() in student_level.lower()
            for lvl in allowed_levels
        ):
            if not student_level:
                needs_verification = True
                missing.append(f"Confirm current education level ({sch.education_level})")
                level_ok = 0.5
            else:
                matched.append(f"Education level ({student_level}) matched")
                level_ok = 1.0
        else:
            hard_fail = True
            missing.append(f"Applicable for {sch.education_level} (profile: {student_level})")
            level_ok = 0.0

        # 6. Course check
        allowed_courses = _parse_csv(sch.allowed_courses)
        if "All" in allowed_courses or not student_course or any(
            c.split("/")[0].strip().lower() in student_course.lower()
            or student_course.split("/")[0].strip().lower() in c.lower()
            for c in allowed_courses
        ):
            if not student_course:
                needs_verification = True
                missing.append("Specify course name in profile")
                course_ok = 0.5
            else:
                matched.append(f"Course stream ({student_course}) eligible")
                course_ok = 1.0
        else:
            hard_fail = True
            missing.append(f"Course restricted to {sch.allowed_courses}")
            course_ok = 0.0

        # 7. Special conditions (gender / disability / institution)
        special_ok = 1.0
        if sch.gender_requirement != "All":
            if not student_gender:
                needs_verification = True
                missing.append(f"Scheme requires {sch.gender_requirement} applicants (gender optional in profile — verify eligibility)")
                special_ok = 0.5
            elif student_gender.lower() != sch.gender_requirement.lower():
                hard_fail = True
                missing.append(f"Scheme is exclusively for {sch.gender_requirement} students")
                special_ok = 0.0
            else:
                matched.append(f"Gender criteria ({sch.gender_requirement}) matched")

        if sch.disability_requirement != "All":
            if "PWD" not in student_disability.upper():
                hard_fail = True
                missing.append("Requires benchmark disability (UDID ≥40%)")
                special_ok = 0.0
            else:
                matched.append("Disability (PWD) criteria matched")

        if sch.institution_type != "All" and student_inst and sch.institution_type.lower() != student_inst.lower():
            needs_verification = True
            missing.append(f"Confirm {sch.institution_type} institution accreditation")

        # ML Random Forest probability + Content-based similarity
        feat = np.array([[marks_margin, income_ok, state_ok, category_ok, level_ok, course_ok, special_ok]])
        ml_prob = float(_RF_MODEL.predict_proba(feat)[0][1])
        content_sim = float(tfidf_scores[idx]) if idx < len(tfidf_scores) else 0.3

        total_checks = max(1, len(matched) + len(missing))
        rule_ratio = len(matched) / total_checks
        raw_score = (0.62 * rule_ratio + 0.28 * ml_prob + 0.10 * min(1.0, content_sim * 2.2)) * 100.0
        if hard_fail:
            raw_score = min(raw_score, 48.0)
        elif needs_verification:
            raw_score = max(55.0, min(raw_score, 84.0))
        else:
            raw_score = max(78.0, min(99.0, raw_score))

        match_score = int(round(raw_score))

        req_docs = []
        try:
            req_docs = json.loads(sch.required_documents)
        except Exception:
            req_docs = _parse_csv(sch.required_documents)

        if hard_fail:
            status = "Not Eligible"
            reasons = f"Your profile currently misses mandatory criteria ({'; '.join(missing[:2])})."
            next_steps = [
                "Review the missing criteria above to check if any profile fields need correction.",
                "Focus on schemes listed under Eligible or Possibly Eligible.",
            ]
        elif needs_verification:
            status = "Possibly Eligible – Additional Verification Required"
            reasons = "Core profile indicators align well, though additional document or profile details are needed to confirm full eligibility."
            next_steps = [
                "Update any missing fields in My Profile.",
                f"Upload and screen required documents: {', '.join(req_docs[:3])}.",
                f"Review official guidelines before {sch.last_date}.",
            ]
        else:
            status = "Eligible"
            reasons = f"Strong criteria alignment ({match_score}% match) across academic marks, income, state, category, and course."
            next_steps = [
                f"Prepare & verify documents via AI Screening: {', '.join(req_docs[:4])}.",
                f"Submit application on the official portal before {sch.last_date}.",
                "Track your application reference ID in Application Tracker.",
            ]

        entry = {
            "scholarship": {
                "id": sch.id,
                "name": sch.name,
                "organization": sch.organization,
                "amount": sch.amount,
                "category_type": sch.category_type,
                "state_eligibility": sch.state_eligibility,
                "eligibility_criteria": sch.eligibility_criteria,
                "required_documents": req_docs,
                "last_date": sch.last_date,
                "description": sch.description,
                "official_link": sch.official_link,
            },
            "status": status,
            "match_score": match_score,
            "ml_probability": round(ml_prob, 3),
            "matched_criteria": matched,
            "missing_criteria": missing,
            "reasons": reasons,
            "next_steps": next_steps,
        }

        if status == "Eligible":
            eligible.append(entry)
        elif status == "Possibly Eligible – Additional Verification Required":
            possibly_eligible.append(entry)
        else:
            not_eligible.append(entry)

    eligible.sort(key=lambda x: x["match_score"], reverse=True)
    possibly_eligible.sort(key=lambda x: x["match_score"], reverse=True)
    not_eligible.sort(key=lambda x: x["match_score"], reverse=True)

    return {
        "eligible": eligible,
        "possibly_eligible": possibly_eligible,
        "not_eligible": not_eligible,
        "disclaimer": (
            "Eligibility Match Score (%) reflects criteria alignment and ML similarity, "
            "not a guarantee of scholarship award selection."
        ),
    }
