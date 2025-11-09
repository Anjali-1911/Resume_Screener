def generate_suggestions(missing_skills, top_n=5):
    """Rule-based actionable suggestions for missing skills."""
    tips = []
    for skill in missing_skills[:top_n]:
        s_low = skill.lower()
        if 'python' in s_low:
            tips.append({'skill': skill, 'action': 'Take a short Python project: build a data-cleaning script and publish on GitHub.'})
        elif 'machine' in s_low or 'learning' in s_low:
            tips.append({'skill': skill, 'action': 'Complete a focused ML mini-project: classification problem using scikit-learn.'})
        elif 'deep' in s_low or 'tensor' in s_low or 'pytorch' in s_low:
            tips.append({'skill': skill, 'action': 'Follow a 2-week hands-on tutorial on TensorFlow or PyTorch and implement a CNN.'})
        elif 'sql' in s_low:
            tips.append({'skill': skill, 'action': 'Practice SQL queries on sample databases (SELECT, JOIN, GROUP BY).'})
        elif 'docker' in s_low or 'kubernetes' in s_low:
            tips.append({'skill': skill, 'action': 'Containerize a sample app with Docker and deploy it.'})
        elif 'aws' in s_low:
            tips.append({'skill': skill, 'action': 'Create a free-tier AWS account and deploy a small web app.'})
        else:
            tips.append({'skill': skill, 'action': f'Look for an introductory course or tutorial on {skill} and add a small project demonstrating it.'})
    # add general career tips
    tips.append({'skill': 'General', 'action': 'Add quantified achievements (metrics, impact) and keep GitHub portfolio updated.'})
    return tips
