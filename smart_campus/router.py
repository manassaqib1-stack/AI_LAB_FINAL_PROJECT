"""Request validation, normalization and pipeline routing."""
from .ann import encode_request, predict_mlp, predict_perceptron
from .logic_kb import validate_request
from .csp import solve_schedule
from .navigation import find_route

REQUEST_TYPES = {"navigation_only", "eligibility_check", "booking_or_scheduling", "urgent_service_request", "full_service_request"}
REQUIRED = {"role", "request_type"}


def preprocess(raw):
    """Validate required fields, normalize categorical values and prepare a standard request object."""
    if not isinstance(raw, dict):
        raise ValueError("Request must be a JSON object.")
    missing = REQUIRED - raw.keys()
    if missing:
        raise ValueError("Missing required field(s): " + ", ".join(sorted(missing)))
    request = dict(raw)
    request["role"] = str(request["role"]).strip().lower()
    request["request_type"] = str(request["request_type"]).strip().lower()
    if request["role"] not in {"student", "instructor", "staff"}:
        raise ValueError("role must be student, instructor or staff.")
    if request["request_type"] not in REQUEST_TYPES:
        raise ValueError("Unsupported request_type. Use one of: " + ", ".join(sorted(REQUEST_TYPES)))
    request.setdefault("eligible", True)
    if not isinstance(request["eligible"], bool):
        raise ValueError("eligible must be true or false.")
    for field in ("severity", "time_sensitivity", "crowd_level"):
        try: request[field] = max(0, min(10, int(request.get(field, 1))))
        except (TypeError, ValueError): raise ValueError(f"{field} must be an integer from 0 to 10.")
    try: request["distance"] = max(0.0, min(20.0, float(request.get("distance", 1))))
    except (TypeError, ValueError): raise ValueError("distance must be a number from 0 to 20.")
    for field in ("origin", "destination"):
        if field in request: request[field] = str(request[field]).strip()
    return request


def route_request(raw):
    """Route the request through only the required AI modules and aggregate a single response."""
    request = preprocess(raw)
    kind, results, pipeline = request["request_type"], {}, ["Input & Preprocessing", "Request Router"]
    needs_ann = kind in {"urgent_service_request", "full_service_request"}
    if needs_ann:
        features = encode_request(request)
        results["perceptron"] = predict_perceptron(features)
        results["priority"] = predict_mlp(features)
        pipeline.append("ANN Priority (Perceptron + MLP)")
    if kind in {"eligibility_check", "booking_or_scheduling", "urgent_service_request", "full_service_request"}:
        results["logic"] = validate_request(request)
        pipeline.append("Logic / Knowledge Base")
        if not results["logic"]["allowed"]:
            return _final(request, pipeline, results, "Request rejected by rule-based validation; CSP and navigation were not executed.")
    if kind in {"booking_or_scheduling", "full_service_request"}:
        results["schedule"] = solve_schedule(request.get("activities"))
        pipeline.append("CSP Scheduler")
    if kind in {"navigation_only", "full_service_request"}:
        if not request.get("origin") or not request.get("destination"):
            raise ValueError("origin and destination are required for navigation requests.")
        results["route"] = find_route(request["origin"], request["destination"],
                                       weighted=request.get("weighted_route", True),
                                       heuristic_available=request.get("heuristic_available", True))
        pipeline.append("Search & Navigation")
    if kind == "urgent_service_request":
        results["service"] = {"status": "Escalated", "message": "Urgent service request prioritized for staff attention."}
    summary = "Request processed successfully."
    if results.get("route", {}).get("found"):
        summary += " Route: " + " -> ".join(results["route"]["path"]) + f" (cost {results['route']['cost']})."
    if results.get("schedule", {}).get("success"):
        summary += " A conflict-free resource schedule was generated."
    if results.get("priority"):
        summary += " Predicted priority: " + results["priority"]["priority"] + "."
    return _final(request, pipeline, results, summary)


def _final(request, pipeline, results, summary):
    """Construct the unified final response with request, executed pipeline and module results."""
    return {"status": "success" if results.get("logic", {}).get("allowed", True) else "rejected",
            "request_id": request.get("request_id", "SC-LOCAL-001"), "request_type": request["request_type"],
            "pipeline": pipeline + ["Final Response Layer"], "results": results, "final_message": summary}
