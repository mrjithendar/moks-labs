import sys
from collections import Counter

print('python', sys.version.split()[0])

# --- Reconstructed glue (the article does not show it) ---
SECTIONS = {'ambiguities': 'Ambiguities', 'assumptions': 'Assumptions', 'questions': 'Questions'}


def flaky_api(requirement):
    raise TimeoutError('always times out')


# --- Article code, copied as it stands ---
def agent_loop(requirement, instructions, feedback=(), max_turns=6):
    wanted = [key for key in SECTIONS if any(key in text.lower() for text in [*instructions, *feedback])]
    use_glossary = any("glossary" in text.lower() for text in instructions)
    for turn in range(1, max_turns + 1):
        if use_glossary:  # a model that keeps choosing the same failing tool call
            try:
                flaky_api(requirement)
            except TimeoutError:
                continue
        draft = [f"Facts: {requirement}"] + [f"{SECTIONS[key]} ..." for key in wanted]
        return {"status": "done", "turns": turn, "output": "\n".join(draft)}
    return {"status": "max_turns_reached", "turns": max_turns, "output": ""}


def vague_grader(output):
    ok = all(heading in output for heading in SECTIONS.values())
    return {"passed": ok, "gaps": [] if ok else ["needs improvement"]}


def rubric_grader(output):
    criteria = {key: heading in output for key, heading in SECTIONS.items()}
    gaps = [f"Missing section: {key}" for key, passed in criteria.items() if not passed]
    return {"passed": not gaps, "criteria": criteria, "gaps": gaps}


def on_ticket_changed(event, instructions):
    return {"ticket": event["ticket"], **verification_loop(event["text"], instructions)}


def analyst(saved_reviews, min_runs=3):
    recurring = Counter(gap for review in saved_reviews for gap in review["gaps"])
    return [f"Always include a section for {gap.split(': ')[1]}." for gap, n in recurring.items() if n >= min_runs]


# --- Reconstructed verification loop driver ---
def verification_loop(requirement, instructions, grader=rubric_grader, max_iterations=3):
    feedback = []
    first_feedback = None
    reviews = []
    for i in range(1, max_iterations + 1):
        run = agent_loop(requirement, instructions, feedback)
        grade = grader(run["output"])
        reviews.append(grade)
        if grade["passed"]:
            return {"status": "satisfied", "iterations": i, "first_feedback": first_feedback, "reviews": reviews, "output": run["output"]}
        feedback = grade["gaps"]
        if first_feedback is None:
            first_feedback = feedback
    return {"status": "max_iterations_reached", "iterations": max_iterations, "first_feedback": first_feedback, "reviews": reviews, "output": run["output"]}


fails = 0


def check(name, cond, seen=''):
    global fails
    if cond:
        print('ok', name)
    else:
        fails += 1
        print('NOT OK', name, '| seen:', seen)


BASE = ['List the ambiguities.']

# Loop 1
r = agent_loop('Passwords must be secure.', ['Use the glossary.'])
check('tool always times out: max_turns_reached after six turns, empty output',
      r['status'] == 'max_turns_reached' and r['turns'] == 6 and r['output'] == '', r)
r = agent_loop('Passwords must be secure.', BASE)
check('without a failing tool the agent finishes on turn 1', r['status'] == 'done' and r['turns'] == 1, r)

# Loop 2
v = verification_loop('Passwords must be secure.', BASE, vague_grader)
check('vague grader: max_iterations_reached after 3 iterations, first feedback needs improvement',
      v['status'] == 'max_iterations_reached' and v['iterations'] == 3 and v['first_feedback'] == ['needs improvement'], v)
v10 = verification_loop('Passwords must be secure.', BASE, vague_grader, max_iterations=10)
check('raising the retry limit on the vague grader only gives more failures',
      v10['status'] == 'max_iterations_reached' and v10['iterations'] == 10, v10)
v = verification_loop('Passwords must be secure.', BASE, rubric_grader)
check('rubric grader: satisfied after 2 iterations, first feedback names both gaps',
      v['status'] == 'satisfied' and v['iterations'] == 2 and v['first_feedback'] == ['Missing section: assumptions', 'Missing section: questions'], v)

# Loop 3
e = on_ticket_changed({'ticket': 'T-1', 'text': 'Passwords must be secure.'}, BASE)
check('event handler runs the verification loop and keeps the ticket',
      e['ticket'] == 'T-1' and e['status'] == 'satisfied', e)

# Loop 4
reqs = [f'Requirement {i}' for i in range(5)]
saved = [{'gaps': verification_loop(q, BASE)['first_feedback']} for q in reqs]
prop = analyst(saved)
check('analyst proposes one instruction per recurring gap',
      prop == ['Always include a section for assumptions.', 'Always include a section for questions.'], prop)
check('analyst keeps nothing when gaps recur in fewer runs than min_runs', analyst(saved[:2]) == [] or analyst(saved, min_runs=6) == [], analyst(saved, min_runs=6))


def first_draft_scores(instructions):
    scores = {k: 0 for k in SECTIONS}
    for q in reqs:
        out = agent_loop(q, instructions)['output']
        for k, h in SECTIONS.items():
            scores[k] += h in out
    return scores


before = first_draft_scores(BASE)
after = first_draft_scores(BASE + prop)
print('before', before, 'after', after)
check('first-draft checks go from 5/15 to 15/15', sum(before.values()) == 5 and sum(after.values()) == 15, (before, after))
check('before/after per criterion as in the article',
      before == {'ambiguities': 5, 'assumptions': 0, 'questions': 0} and after == {'ambiguities': 5, 'assumptions': 5, 'questions': 5}, (before, after))
check('no criterion got worse', all(after[k] >= before[k] for k in SECTIONS))

sys.exit(1 if fails else 0)
