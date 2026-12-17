from app.repositories.factory import repositories


def add_favorite(student_id, course_id):
    repo = repositories()

    with repo.unit_of_work.transaction():
        if not repo.favorite.course_exists(course_id):
            raise ValueError('Course not found.')

        return repo.favorite.add(student_id, course_id) == 1


def remove_favorite(student_id, course_id):
    repo = repositories()

    with repo.unit_of_work.transaction():
        return repo.favorite.remove(student_id, course_id) == 1
