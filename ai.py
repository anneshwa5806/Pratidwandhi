import os
from langchain_google_genai import ChatGoogleGenerativeAI

os.environ["GOOGLE_API_KEY"] = "AIzaSyCornnXNOnVeh7SbAYCw3aM_ffqasajqWo"

def analyze_exercise_metrics(metrics_file="exercise_metrics.txt"):
    try:
        with open(metrics_file, "r") as f:
            data = f.read()
    except FileNotFoundError:
        return "No exercise metrics found. Complete a workout first."

    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)

    prompt = f"""You are a Sports Authority of India (SAI) certified coach and fitness evaluator.

METRICS DATA:
{data}

ANALYZE AND PROVIDE:

1. BODY CONDITION ASSESSMENT
   - Flexibility level (stiff/average/flexible)
   - Explosive power (lower body strength)
   - Muscular endurance capacity
   - Core stability and control
   - Cardiovascular fitness indicator
   - Coordination and rhythm

2. ATHLETIC PROFILE TYPE
   - Identify body type tendency (power/endurance/agility/mixed)
   - Natural movement strengths
   - Energy system dominance (aerobic vs anaerobic)

3. RECOMMENDED SPORTS (Top 5)
   - List sports that match this body profile
   - Explain WHY each sport suits this athlete's physical traits

4. KEY AREAS TO DEVELOP
   - 3 specific physical qualities to improve
   - Simple drills for each

5. OVERALL FITNESS SCORE: X/100

Be specific based on actual test scores. Keep it actionable."""

    return llm.invoke(prompt).content


if __name__ == "__main__":
    print(analyze_exercise_metrics())
