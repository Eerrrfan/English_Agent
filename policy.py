import re
import statistics

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
START_LEVEL = "B1"
SKILL_PLAN = ["writing", "extended_writing", "grammar", "vocabulary", "reading"]

RUBRIC = {
    "A1": "Can use familiar everyday expressions and very basic phrases; can produce simple sentences about personal details.",
    "A2": "Can communicate in simple routine tasks; can describe familiar aspects of background and immediate needs in simple terms.",
    "B1": "Can produce connected text on familiar topics, describe experiences, explain opinions, and give brief reasons.",
    "B2": "Can produce clear, detailed text on a range of subjects, explain a viewpoint, compare options, and develop arguments with relevant support.",
    "C1": "Can produce well-structured, fluent text on complex subjects, use language flexibly, and develop ideas with controlled organisation.",
    "C2": "Can produce precise, nuanced, well-organised language and handle complex meaning with very high flexibility. A five-task screening cannot certify C2."
}

# Every level has a different prompt for each task. Q1 and Q2 are deliberately distinct.
QUESTION_BANK = {
    "writing": {
        "A1": "Write 4-5 simple sentences about a normal day in your life. Say what you do in the morning and evening, and mention one activity you enjoy.",
        "A2": "Write a short message to a new colleague describing your daily routine, your responsibilities, and one activity you enjoy after work. Give a few details.",
        "B1": "Describe a personal goal you have tried to achieve. Explain why it matters to you, what steps you have taken, and what you learned from the experience.",
        "B2": "Some people believe that changing jobs regularly is the best way to develop a career, while others prefer long-term employment. Discuss both views and support your opinion with examples.",
        "C1": "Evaluate how far professional success depends on individual ability rather than social and economic circumstances. Develop a balanced argument with relevant examples.",
        "C2": "Critically examine the claim that personal fulfilment is increasingly defined by professional achievement. Qualify your position and address plausible counterarguments."
    },
    "extended_writing": {
        "A1": "Write 4-5 sentences about a memorable day. Say where you went, who was with you, and what you did.",
        "A2": "Write an email to a friend about a place you visited recently. Describe what you saw, what you did there, and whether you would recommend it.",
        "B1": "Tell a story about a time when a plan did not work as expected. Describe the situation, explain how you responded, and say what you would do differently now.",
        "B2": "A city is deciding whether to spend more money on public transport or on building new roads. Compare the likely effects of both choices and recommend one, explaining your reasoning.",
        "C1": "A growing number of organisations use automated systems to make decisions that affect people. Discuss the benefits, risks, and safeguards that should guide their use.",
        "C2": "Assess whether greater access to information necessarily produces better-informed societies. Build a coherent argument that distinguishes access, understanding, and judgement."
    },
    "grammar": {
        "A1": "Write 5 short sentences about a person in your family. Include their name, age, job or studies, where they live, and one thing they do every day. Use 'am/is/are' and the present simple.",
        "A2": "Write 6-8 sentences about a recent weekend and your plans for the next one. Use the past simple, present simple, and 'going to' future.",
        "B1": "Describe a decision you have made. Include what you were doing before it, what has happened since, and what you would do if a similar situation happened again. Use a range of tenses and at least one conditional.",
        "B2": "Explain how a workplace problem should be solved. Include a passive construction, a defining or non-defining relative clause, reported speech, and a conditional sentence naturally.",
        "C1": "Describe a policy change that could affect your community. Use a range of subordinate clauses, modal verbs, and tense forms to express probability, obligation, and consequences.",
        "C2": "Write a carefully qualified response to a complex hypothetical situation. Demonstrate precise control of modality, inversion or emphasis where natural, and complex clause structures."
    },
    "vocabulary": {
        "A1": "Imagine you are describing your home to a visitor. Name and describe at least five things in it, and explain where they are.",
        "A2": "Describe a place in your town that visitors might enjoy. Use words about its appearance, atmosphere, facilities, and things people can do there.",
        "B1": "Explain how people can maintain a healthy lifestyle when they have a busy schedule. Use specific vocabulary and practical examples rather than listing general advice.",
        "B2": "Discuss how online learning has changed education. Use precise vocabulary to describe opportunities, limitations, and the effects on different groups of learners.",
        "C1": "Analyse how urban development can influence the identity and economic life of a neighbourhood. Distinguish immediate effects from longer-term consequences.",
        "C2": "Examine the relationship between cultural identity, globalisation, and linguistic change. Use nuanced distinctions and define any concepts that are central to your argument."
    },
    "reading": {
        "A1": (
            "Lena works in a small shop near her home. She starts work at nine o'clock. At lunchtime, she eats a sandwich in the park. She finishes work at five and walks home.",
            "Answer all three parts: (1) Where does Lena work? (2) What time does she start work? (3) How does she get home?"
        ),
        "A2": (
            "Last month, Daniel joined a local cooking class because he wanted to prepare healthier meals. The class meets every Wednesday evening. At first, he found the recipes difficult, but the teacher showed him how to plan each step. Daniel now cooks dinner for his family twice a week.",
            "Answer all three parts: (1) Why did Daniel join the class? (2) When does the class meet? (3) What does Daniel do differently now?"
        ),
        "B1": (
            "A neighbourhood library noticed that fewer teenagers were visiting after school. A survey showed that many students wanted a quiet place to work with reliable internet. The library used a small grant to create study tables and extend its opening hours twice a week. After two months, visits increased, and students said the new space helped them complete group projects.",
            "Answer all four parts: (1) What problem did the library notice? (2) What did the survey reveal? (3) Name two changes the library made. (4) What evidence suggests the changes were useful?"
        ),
        "B2": (
            "Several cities have introduced bike-sharing schemes to reduce traffic and pollution. Their success depends on more than the number of bicycles available. Safe cycle lanes, convenient parking points, and affordable fees influence whether residents use the service. Where these elements are poorly coordinated, the schemes may fail to become part of daily commuting. Some cities have therefore linked bicycle networks to public transport stations and adjusted prices for frequent users.",
            "Answer all four parts: (1) What are bike-sharing schemes intended to reduce? (2) Identify three factors that influence their success. (3) Why might poor coordination limit daily use? (4) What two measures have some cities introduced, and what problem do they address?"
        ),
        "C1": (
            "Public discussion of artificial intelligence often swings between exaggerated optimism and alarm. Both positions can obscure the practical choices facing institutions. The effects of a system depend on its capabilities and on how it is introduced, monitored, and governed. Organisations must provide ongoing evaluation, staff training, and clear accountability. Without these measures, even a technically reliable system may reproduce existing institutional weaknesses or make errors difficult to challenge.",
            "Answer all four parts: (1) How can extreme public positions affect discussion? (2) Which factors shape the effects of an AI system? (3) Why are evaluation, training, and accountability all necessary? (4) What risk remains even when a system is technically reliable?"
        ),
        "C2": (
            "The language of resilience is common in economic and social policy. It can draw attention to the capacity to withstand disruption, but it may also shift responsibility onto communities expected to absorb repeated shocks. A rigorous account asks who bears the costs of recovery, which vulnerabilities remain, and whether the causes of disruption are changed. Resilience, in this sense, should not be treated simply as a measure of how quickly a system returns to its previous state; it also invites scrutiny of whether that previous state was equitable or sustainable.",
            "Answer all four parts: (1) What positive function can the concept of resilience serve? (2) How might its use shift responsibility unfairly? (3) Which three questions form a more rigorous assessment? (4) Why is returning to the previous state not necessarily sufficient?"
        )
    }
}


def question_for(number, level):
    if not 1 <= int(number) <= 5:
        raise ValueError("The examination contains exactly five questions.")
    level = level if level in LEVELS else START_LEVEL
    skill = SKILL_PLAN[int(number) - 1]
    if skill == "reading":
        passage, text = QUESTION_BANK["reading"][level]
        return {"text": text, "passage": passage, "skill": skill, "level": level, "number": int(number)}
    bank_key = "writing" if skill == "writing" else skill
    return {"text": QUESTION_BANK[bank_key][level], "passage": "", "skill": skill, "level": level, "number": int(number)}


def score_for_skill(evaluation, skill):
    if skill == "grammar":
        return float(evaluation.get("grammar", 0))
    if skill == "vocabulary":
        return float(evaluation.get("vocabulary", 0))
    if skill == "reading":
        return float(evaluation.get("reading") or 0)
    vals = [evaluation.get(k) for k in ("grammar", "vocabulary", "coherence", "task")]
    vals = [float(v) for v in vals if v is not None]
    return statistics.mean(vals) if vals else 0.0


def adjust_level(current_level, score, usable=True):
    if current_level not in LEVELS:
        current_level = START_LEVEL
    if not usable:
        return current_level
    index = LEVELS.index(current_level)
    if score >= 4.15:
        index = min(index + 1, len(LEVELS) - 1)
    elif score <= 2.25:
        index = max(index - 1, 0)
    return LEVELS[index]


def clean_evidence(assessment, answer, question):
    result = dict(assessment)
    answer = str(answer or "").strip()
    result["evidence"] = [
        item for item in result.get("evidence", [])
        if isinstance(item, str) and item.strip() and item.strip() in answer
    ][:6]
    valid_errors = []
    for item in result.get("errors", []):
        if not isinstance(item, dict):
            continue
        original = str(item.get("original", "")).strip()
        if original and original in answer:
            valid_errors.append(item)
    result["errors"] = valid_errors[:8]
    words = re.findall(r"[A-Za-z']+", answer)
    if len(words) < 3 or not re.search(r"[A-Za-z]", answer):
        result["usable"] = False
        result["evidence"] = []
        result["errors"] = []
        result["reason_fa"] = "The response is too short or does not contain enough English to assess reliably."
    if question.get("skill") != "reading":
        result["reading"] = None
    return result


def _weighted_median(items):
    items = sorted(items, key=lambda item: item[0])
    total = sum(weight for _, weight in items)
    cursor = 0.0
    for value, weight in items:
        cursor += weight
        if cursor >= total / 2:
            return value
    return items[-1][0]


def summarize(rows):
    valid = [row for row in rows if row.get("evaluation", {}).get("usable")]
    fields = ["grammar", "vocabulary", "coherence", "task", "reading"]
    scores = {}
    for field in fields:
        values = [
            float(row["evaluation"][field])
            for row in valid
            if row.get("evaluation", {}).get(field) is not None
        ]
        scores[field] = round(statistics.mean(values), 2) if values else None

    if not valid:
        return {
            "level": "Insufficient Evidence", "range": "Not Available",
            "confidence": "Low", "scores": scores, "usable": 0,
            "agreement": "No assessable responses"
        }

    level_items = []
    examiner_gaps = []
    for row in valid:
        evaluation = row.get("evaluation", {})
        level = evaluation.get("level")
        if level not in LEVELS:
            continue
        skill = row.get("question", {}).get("skill", "writing")
        weight = 1.25 if skill in ("writing", "extended_writing") else 1.0
        level_items.append((LEVELS.index(level), weight))
        review = row.get("review", {})
        first = row.get("first_evaluation", {})
        if review.get("level") in LEVELS and first.get("level") in LEVELS:
            examiner_gaps.append(abs(LEVELS.index(review["level"]) - LEVELS.index(first["level"])))

    if not level_items:
        final_level = "Insufficient Evidence"
        band = "Not Available"
    else:
        index = max(0, min(len(LEVELS) - 1, int(_weighted_median(level_items))))
        final_level = LEVELS[index]
        # Report a one-band range unless examiner disagreement or sparse evidence requires wider uncertainty.
        spread = 2 if examiner_gaps and max(examiner_gaps) >= 2 else 1
        low = max(0, index - spread)
        high = min(len(LEVELS) - 1, index + spread)
        band = f"{LEVELS[low]} - {LEVELS[high]}"

    usable_count = len(valid)
    disagreement = max(examiner_gaps) if examiner_gaps else 0
    if usable_count < 4:
        confidence = "Low"
    elif usable_count < 5 or disagreement >= 2:
        confidence = "Limited"
    elif disagreement == 0:
        confidence = "Moderate"
    else:
        confidence = "Moderate"

    return {
        "level": final_level,
        "range": band,
        "confidence": confidence,
        "scores": scores,
        "usable": usable_count,
        "agreement": "High" if disagreement == 0 else ("Moderate" if disagreement == 1 else "Low")
    }
