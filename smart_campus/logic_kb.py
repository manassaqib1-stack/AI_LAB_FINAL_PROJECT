"""First-Order Logic facts, rule-based eligibility and role authorization."""
CAMPUS_NODES = {"Main_Gate", "Bus_Stop", "Medical_Center", "Hostel", "Parking", "Admin_Block", "Student_Services", "Exam_Hall", "Seminar_Room", "Library", "Science_Block", "AI_Lab", "Cafeteria"}
RULES = [
    "R1: Student(x) AND Completed(x, ProgrammingFundamentals) => Eligible(x, AI).",
    "R2: Teaches(x, AI) => Instructor(x, AI).",
    "R3: Enrolled(x, AI) => UsesLab(x, Lab1).",
    "R4: Instructor(x, AI) => UsesLab(x, Lab1).",
    "Campus policy: an eligible student, an AI instructor, or authorized staff may use AI_Lab.",
    "Campus policy: only instructor/staff roles may request Exam_Hall and Admin_Block."
]
RESTRICTED = {"Exam_Hall": {"instructor", "staff"}, "Admin_Block": {"instructor", "staff"}}


def infer_facts(request):
    """Apply the assignment's FOL rules to request facts and return derived predicates."""
    role = request.get("role")
    completed = set(request.get("completed_courses", []))
    enrolled = set(request.get("enrolled_courses", []))
    teaches = set(request.get("teaches_courses", []))
    student_fact = role == "student"
    instructor_fact = role == "instructor" or "AI" in teaches
    eligible_ai = student_fact and "ProgrammingFundamentals" in completed
    uses_lab = ("AI" in enrolled) or (instructor_fact and "AI" in teaches)
    return {
        "Student(x)": student_fact,
        "Instructor(x, AI)": instructor_fact and "AI" in teaches,
        "Eligible(x, AI)": eligible_ai,
        "UsesLab(x, Lab1)": uses_lab,
        "Completed(x, ProgrammingFundamentals)": "ProgrammingFundamentals" in completed,
        "Enrolled(x, AI)": "AI" in enrolled,
        "Teaches(x, AI)": "AI" in teaches
    }


def validate_request(request):
    """Check eligibility, FOL-derived AI-lab access and restricted destination permissions."""
    role, destination = request["role"], request.get("destination", "")
    if not request.get("eligible", True):
        return {"allowed": False, "reason": "Knowledge Base: user is not eligible for this service.", "inferred_facts": infer_facts(request)}
    facts = infer_facts(request)
    if destination == "AI_Lab":
        if role == "student" and not facts["UsesLab(x, Lab1)"]:
            return {"allowed": False, "reason": "FOL rejection: student must be enrolled in AI (R3) to use Lab1. R1 separately derives AI eligibility from ProgrammingFundamentals.", "inferred_facts": facts}
        if role == "instructor" and not facts["UsesLab(x, Lab1)"]:
            return {"allowed": False, "reason": "FOL rejection: instructor must teach AI (R2 then R4) to use Lab1.", "inferred_facts": facts}
        if role == "staff":
            return {"allowed": True, "reason": "Campus policy: staff access to AI_Lab is permitted.", "inferred_facts": facts}
    if destination in RESTRICTED and role not in RESTRICTED[destination]:
        return {"allowed": False, "reason": f"Knowledge Base: role '{role}' is not authorized for {destination}.", "inferred_facts": facts}
    return {"allowed": True, "reason": "Knowledge Base: request is supported by role and eligibility rules.", "inferred_facts": facts}


def entails(fact, request):
    """Answer a limited entailment query using the assignment's explicit FOL predicates."""
    normalized = fact.strip().lower()
    facts = infer_facts(request)
    result = validate_request(request)
    mapping = {
        "authorized": result["allowed"], "allowed": result["allowed"],
        "eligible": result["allowed"] and (request.get("destination") != "AI_Lab" or facts["Eligible(x, AI)"]),
        "eligible(x, ai)": facts["Eligible(x, AI)"],
        "useslab(x, lab1)": facts["UsesLab(x, Lab1)"],
        "instructor(x, ai)": facts["Instructor(x, AI)"],
        "known_destination": request.get("destination") in CAMPUS_NODES
    }
    return bool(mapping.get(normalized, False))
