"""Constraint Satisfaction Problem scheduler for rooms, time slots and resources."""
ROOMS = ["Room_A", "Room_B", "Lab_1", "Seminar_Room"]
SLOTS = ["09:00", "11:00", "14:00"]


def _consistent(candidate, assigned, constraints):
    """Check inequality and precedence constraints against assignments already made."""
    for other, relation in constraints.get(candidate["activity"], {}).items():
        if other not in assigned:
            continue
        if relation == "different_slot" and candidate["slot"] == assigned[other]["slot"]:
            return False
        if relation == "different_room" and candidate["room"] == assigned[other]["room"]:
            return False
        if relation == "before" and not candidate["slot"] < assigned[other]["slot"]:
            return False
        if relation == "after" and not candidate["slot"] > assigned[other]["slot"]:
            return False
    return True


def solve_schedule(activities=None):
    """Use backtracking to find a conflict-free room and slot assignment for requested activities."""
    activities = activities or ["Advising", "Lab_Session", "Project_Meeting"]
    constraints = {
        "Advising": {"Lab_Session": "different_slot"},
        "Lab_Session": {"Advising": "different_slot", "Project_Meeting": "before"},
        "Project_Meeting": {"Lab_Session": "after"}
    }
    domains = {name: [{"activity": name, "room": room, "slot": slot} for slot in SLOTS for room in ROOMS] for name in activities}
    assigned = {}
    def backtrack(index):
        """Recursively assign the next activity and backtrack when any constraint is violated."""
        if index == len(activities):
            return True
        activity = activities[index]
        for candidate in domains[activity]:
            if _consistent(candidate, assigned, constraints):
                assigned[activity] = candidate
                if backtrack(index + 1):
                    return True
                assigned.pop(activity)
        return False
    if backtrack(0):
        return {"success": True, "assignments": [assigned[name] for name in activities], "message": "Conflict-free schedule found."}
    return {"success": False, "assignments": [], "message": "No feasible schedule exists for the supplied activities and constraints."}
