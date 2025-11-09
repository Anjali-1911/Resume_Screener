import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import base64
from io import BytesIO
from PIL import Image
import pandas as pd

def create_base64_image(dpi=100, optimize=True):
    """Convert matplotlib figure to base64 string with optional dpi/optimization"""
    buffer = BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight', dpi=dpi)
    plt.close()
    buffer.seek(0)
    if optimize:
        # Use PIL to re-save and optimize (may reduce size)
        img = Image.open(buffer)
        out_buf = BytesIO()
        img.save(out_buf, format='PNG', optimize=True)
        out_buf.seek(0)
        data = out_buf.getvalue()
        out_buf.close()
        buffer.close()
        return base64.b64encode(data).decode('utf-8')
    else:
        image_png = buffer.getvalue()
        buffer.close()
        return base64.b64encode(image_png).decode('utf-8')

def skill_match_donut(found_skills, missing_skills):
    """Create a donut chart showing skill match percentage"""
    plt.figure(figsize=(6, 6))
    total = len(found_skills) + len(missing_skills)
    sizes = [len(found_skills), len(missing_skills)]
    labels = ['Matched Skills', 'Missing Skills']
    colors = ['#4CAF50', '#FF5722']
    
    plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
            pctdistance=0.85, wedgeprops=dict(width=0.5))
    plt.title('Skill Match Overview', pad=20, size=14)
    return create_base64_image(dpi=100)

def skill_category_bars(skills_dict):
    """Create horizontal bar chart showing skills by category"""
    plt.figure(figsize=(8, 5))
    categories = {
        'Programming': ['Python', 'Java', 'C++', 'JavaScript', 'SQL'],
        'Frameworks': ['Flask', 'Django', 'React', 'Node.js'],
        'Data Science': ['Machine Learning', 'Deep Learning', 'TensorFlow', 'Pandas', 'NumPy'],
        'Soft Skills': ['Communication', 'Problem Solving', 'Teamwork'],
        'Tools': ['Git', 'Linux']
    }
    
    category_scores = {}
    for cat, skills in categories.items():
        matched = sum(1 for s in skills if s in skills_dict)
        total = len(skills)
        category_scores[cat] = (matched / total * 100) if total > 0 else 0
    
    categories = list(category_scores.keys())
    scores = list(category_scores.values())
    
    plt.barh(categories, scores, color='#2563EB')
    plt.xlabel('Match Percentage')
    plt.title('Skills by Category', pad=20)
    
    # Add percentage labels
    for i, v in enumerate(scores):
        plt.text(v + 1, i, f'{v:.1f}%', va='center')
    
    return create_base64_image(dpi=100)

def experience_level_gauge(match_percent):
    """Create a gauge chart showing experience level"""
    plt.figure(figsize=(6, 3))
    
    # Define the gauge angles
    angles = np.linspace(0, 180, 100)
    ratings = ['Entry', 'Junior', 'Mid', 'Senior', 'Expert']
    
    # Create the gauge background
    plt.subplot(1, 1, 1, projection='polar')
    plt.plot(np.deg2rad(angles), [1]*100, 'lightgray', lw=2)
    
    # Plot the value
    value_angle = match_percent * 180 / 100
    plt.plot(np.deg2rad([0, value_angle]), [0, 1], 'r', lw=3)
    
    # Customize the plot
    plt.ylim(0, 1)
    plt.xlim(0, np.pi)
    
    # Remove unnecessary elements
    plt.grid(False)
    plt.xticks([])
    plt.yticks([])
    
    # Add labels
    for i, rating in enumerate(ratings):
        angle = i * 45
        plt.text(np.deg2rad(angle), 1.2, rating, 
                ha='center', va='center')
    
    plt.title('Experience Level Indicator', pad=20)
    return create_base64_image(dpi=100)

def skill_timeline(resume_data, all_skills):
    """Create a timeline visualization of when skills appear in the resume"""
    plt.figure(figsize=(10, 5))
    
    # Create mock timeline data (you would need to extract this from resume text)
    years = np.arange(2020, 2026)
    skills_matrix = np.random.rand(len(all_skills), len(years))
    
    # Create heatmap
    sns.heatmap(skills_matrix, xticklabels=years, yticklabels=all_skills,
                cmap='YlOrRd', cbar_kws={'label': 'Skill Usage Intensity'})
    
    plt.title('Skills Timeline', pad=20)
    plt.xlabel('Year')
    plt.ylabel('Skills')
    # Use a slightly lower dpi for heatmap
    return create_base64_image(dpi=100)

def generate_all_visualizations(result_data):
    """Generate all visualizations for a resume"""
    found_skills = result_data.get('found', [])
    missing_skills = result_data.get('missing', [])
    match_percent = result_data.get('match_percent', 0)
    
    return {
        'skill_match': skill_match_donut(found_skills, missing_skills),
        'skill_categories': skill_category_bars(set(found_skills)),
        'experience_gauge': experience_level_gauge(match_percent),
        'skill_timeline': skill_timeline(result_data, found_skills + missing_skills)
    }