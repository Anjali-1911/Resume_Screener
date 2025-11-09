import json, os, re
from fuzzywuzzy import fuzz
from collections import Counter

DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'job_skills.json')
with open(DATA_FILE, 'r', encoding='utf-8') as f:
    JOB_SKILLS = json.load(f)


def normalize(text):
    return re.sub(r'[^a-z0-9\s]', ' ', text.lower())


def _score_presence_and_frequency(found_counts, total_required):
    """Compute a composite score [0..100] given found skill counts and total required skills.

    - Presence (50%): fraction of required skills present (0..1)
    - Frequency (30%): normalized sum of occurrences (capped) gives more weight when skills appear multiple times
    - Diversity bonus (20%): rewards resumes that include keywords across many different required skills (reduces ties)
    """
    present = len([k for k, v in found_counts.items() if v > 0])
    presence_frac = present / max(total_required, 1)

    # frequency component: sum log(1 + count) to reduce impact of repetition, normalized by total_required
    freq_score = sum((v and (v if isinstance(v, int) else 1) for v in found_counts.values()))
    # normalize frequency roughly by total_required*2 to keep component in reasonable range
    freq_frac = min(1.0, freq_score / max(total_required * 2, 1))

    diversity_frac = presence_frac  # currently tied to presence; can be enhanced later

    composite = (0.5 * presence_frac) + (0.3 * freq_frac) + (0.2 * diversity_frac)
    return round(composite * 100, 2)


def extract_skills(resume_text, job_key='default', threshold=72, return_per_role=False):
    """Extract skills and compute match scores.

    Supports:
    - job_key: either a single string role key, or a list/tuple of role keys to aggregate
    - threshold: fuzzy matching threshold
    - return_per_role: when True, also returns per-role breakdowns

    Returns (found, missing, highlights, match_percent) for backward compatibility.

    If job_key is a list, the function aggregates required skills across roles (union) and computes a combined score.
    """
    resume_norm = normalize(resume_text)
    tokens = resume_norm.split()

    # allow passing a single role or list of roles
    if isinstance(job_key, (list, tuple, set)):
        roles = list(job_key)
    else:
        roles = [job_key]

    # Build a combined required skill list (union) while preserving order
    combined = []
    role_skill_map = {}
    for r in roles:
        skills_for_r = JOB_SKILLS.get(r, JOB_SKILLS.get('default', []))
        role_skill_map[r] = skills_for_r
        for s in skills_for_r:
            if s not in combined:
                combined.append(s)

    total_required = len(combined)

    found = []
    highlights = Counter()
    per_role_found = {r: [] for r in roles}

    for skill in combined:
        s_norm = normalize(skill)
        count = 0
        if s_norm and s_norm in resume_norm:
            count = resume_norm.count(s_norm)
        else:
            score = fuzz.partial_ratio(s_norm, resume_norm)
            if score >= threshold:
                count = 1

        if count > 0:
            found.append(skill)
            highlights[skill] += count
            # mark found for any role that requires this skill
            for r, skills in role_skill_map.items():
                if skill in skills:
                    per_role_found[r].append(skill)

    missing = [s for s in combined if s not in found]

    # compute composite score using presence + frequency + diversity
    match_percent = _score_presence_and_frequency(highlights, total_required)

    if return_per_role:
        per_role_scores = {}
        for r in roles:
            req = len(role_skill_map.get(r, []))
            found_count = len(per_role_found.get(r, []))
            per_role_scores[r] = round(found_count / max(req, 1) * 100, 2)
        return found, missing, dict(highlights), match_percent, per_role_scores

    return found, missing, dict(highlights), match_percent


def highlight_text(resume_text, found_skills):
    # simple HTML highlighter for found skills (case-insensitive)
    out = resume_text
    for skill in sorted(found_skills, key=len, reverse=True):
        try:
            out = re.sub('(?i)(' + re.escape(skill) + ')', r'<mark>\1</mark>', out)
        except Exception:
            pass
    return out
