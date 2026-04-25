import json
import os
import sys
import traceback
from datetime import datetime

# Ensure the current directory is in the path for modular imports [cite: 22, 23]
sys.path.append(os.path.dirname(os.path.realpath(__file__)))

try:
    from signals.fetcher import fetch_all_feeds, load_sample_data
    from signals.parser import parse_entries
    from signals.scorer import score_all
except ImportError as e:
    print(f"Import Error: {str(e)}")

def pipeline_handler(event, context):
    """
    Orchestrator function that runs the full detection pipeline. [cite: 19]
    """
    try:
        # 1. ROBUST INPUT PARSING
        # Some CLI environments pass 'event' as a string; others as a dict
        params = {}
        if isinstance(event, str):
            try:
                params = json.loads(event)
            except:
                params = {}
        elif isinstance(event, dict):
            # Check if coming from API Gateway body or direct invoke
            body = event.get("body")
            if isinstance(body, str):
                params = json.loads(body)
            else:
                params = event

        # 2. MODE SELECTION
        # Explicitly check for 'sample' key in the parsed parameters
        use_sample = params.get("sample") in [True, "true", "True"]

        if use_sample:
            print("[SLS] Mode: Sample Data")
            sample_path = os.path.join(os.path.dirname(__file__), 'data', 'sample_entries.json')
            raw_data = load_sample_data(sample_path)
        else:
            print("[SLS] Mode: Live RSS Feeds")
            raw_data = fetch_all_feeds()

        # 3. SIGNAL EXTRACTION [cite: 38, 45, 46]
        signals = parse_entries(raw_data)

        # 4. SCORING & FORMATTING [cite: 33, 48]
        records = score_all(signals)

        # 5. STRUCTURED OUTPUT [cite: 10, 26, 54]
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "status": "success",
                "signals_detected": len(records),
                "records": records
            }, indent=2)
        }

    except Exception as e:
        # Avoid Unicode characters in error reporting 
        error_text = str(e).encode('ascii', 'ignore').decode('ascii')
        print(f"[SLS ERROR]: {error_text}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Internal Pipeline Error", "details": error_text})
        }

def fetch_handler(event, context):
    """Stateless function for scheduled data ingestion. [cite: 19]"""
    try:
        data = fetch_all_feeds()
        return {"statusCode": 200, "body": json.dumps({"count": len(data)})}
    except Exception as e:
        return {"statusCode": 500, "body": json.dumps({"error": str(e)})}