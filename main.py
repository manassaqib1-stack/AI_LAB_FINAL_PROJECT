"""Command-line entry point for the Smart Campus AI platform."""
import argparse
import json
from pathlib import Path
from smart_campus.router import route_request


def main():
    """Load a sample or user-supplied JSON request, execute its pipeline and print the final response."""
    parser = argparse.ArgumentParser(description="Smart Campus AI Decision Support and Automation System")
    parser.add_argument("--request", help="Path to a JSON request file; defaults to data/sample_full_service.json")
    args = parser.parse_args()
    request_path = Path(args.request) if args.request else Path("data/sample_full_service.json")
    try:
        with request_path.open(encoding="utf-8") as file:
            request = json.load(file)
        response = route_request(request)
        print(json.dumps(response, indent=2, ensure_ascii=False))
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(json.dumps({"status": "error", "message": str(error)}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
