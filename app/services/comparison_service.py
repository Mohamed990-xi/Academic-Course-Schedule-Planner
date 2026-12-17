"""Read-only comparison of two student-owned semester drafts."""
from datetime import time
from itertools import combinations

from app.repositories.factory import repositories


def conflicting_pairs(sections):
    conflicts = []

    for left, right in combinations(sections, 2):
        if (
            left['day'] == right['day']
            and time.fromisoformat(left['start_time']) < time.fromisoformat(right['end_time'])
            and time.fromisoformat(right['start_time']) < time.fromisoformat(left['end_time'])
        ):
            conflicts.append((left['course_code'], right['course_code']))

    return conflicts


def summarize(sections):
    courses = {section['course_id']: section for section in sections}

    return {
        'sections': sections,
        'credits': sum(course['credit_hours'] for course in courses.values()),
        'course_count': len(courses),
        'conflicts': conflicting_pairs(sections)
    }


def compare_plans(student_id, first_id, second_id):
    if first_id == second_id:
        raise ValueError('Select two different saved drafts.')

    repo = repositories().plan
    plans = []

    for plan_id in (first_id, second_id):
        draft = repo.get_draft(student_id, plan_id)

        if draft is None:
            raise LookupError('Draft not found.')

        summary = summarize(repo.comparison_sections(student_id, plan_id))
        summary['plan'] = draft
        summary['semester'] = repo.semester(draft['semester_id'])
        plans.append(summary)

    first, second = plans
    first_courses = {r['course_id']: r['course_code'] for r in first['sections']}
    second_courses = {r['course_id']: r['course_code'] for r in second['sections']}

    return {
        'first': first,
        'second': second,
        'common': sorted(first_courses[key] for key in first_courses.keys() & second_courses.keys()),
        'only_first': sorted(first_courses[key] for key in first_courses.keys() - second_courses.keys()),
        'only_second': sorted(second_courses[key] for key in second_courses.keys() - first_courses.keys()),
        'credit_difference': second['credits'] - first['credits']
    }
