"""
signals/scorer.py — Scoring and Final Record Building.
Takes parsed signals and assigns a 0-100 score.
"""

import utils.config as config
from utils.helpers import current_timestamp

def calculate_score(parsed_data):
    """
    Calculates the signal score based on weights in config.py.
    Caps the final result at 100.
    """
    score = 0
    
    # 1. Base score for competitor detection
    # Note: Using config.SCORING['base_competitor'] to match your config
    if parsed_data.get('competitor'):
        score += config.SCORING.get('base_competitor', 30)
    
    # 2. Negative phrases (capped at 5 to prevent inflated scores)
    matched_keywords = parsed_data.get('matched_keywords', [])
    phrase_count = min(len(matched_keywords), 5)
    score += phrase_count * config.SCORING.get('per_negative_phrase', 8)
    
    # 3. Pain points (capped at 3)
    pain_points = parsed_data.get('pain_points', [])
    pp_count = min(len(pain_points), 3)
    score += pp_count * config.SCORING.get('per_pain_point', 10)
    
    # 4. Churn bonus (look for high-intent keywords)
    churn_keywords = config.PAIN_POINT_MAP.get('churn_signal', [])
    for kw in matched_keywords:
        if kw.lower() in [ck.lower() for ck in churn_keywords]:
            score += config.SCORING.get('churn_bonus', 15)
            break # Only apply bonus once
            
    return min(score, config.SCORING.get('max_score', 100))

def build_reason(score, competitor, pain_points):
    """Generates a human-readable summary for the sales team."""
    if score >= 70:
        conf = "High-confidence"
    elif score >= 45:
        conf = "Medium-confidence"
    else:
        conf = "Low-confidence"
        
    pp_str = ", ".join(pain_points) if pain_points else "general grievance"
    return f"Complaint about {competitor} detected. Pain points: {pp_str}. {conf} signal."

def build_record(parsed_data):
    """Formats the final JSON record for the output file."""
    score = calculate_score(parsed_data)
    competitor = parsed_data.get('competitor', 'Unknown')
    pain_points = parsed_data.get('pain_points', [])
    
    return {
        "company": competitor,
        "signal_type": "competitor_grievance",
        "source_url": parsed_data.get('url', 'No URL'),
        "matched_keywords": parsed_data.get('matched_keywords', []),
        "pain_points": pain_points,
        "signal_score": score,
        "detected_at": current_timestamp(),
        "reason": build_reason(score, competitor, pain_points)
    }

def score_all(parsed_entries):
    """Scores a batch of entries and sorts them by score (highest first)."""
    records = [build_record(entry) for entry in parsed_entries]
    return sorted(records, key=lambda x: x['signal_score'], reverse=True)