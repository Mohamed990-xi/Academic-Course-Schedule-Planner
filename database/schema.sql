PRAGMA foreign_keys = ON;


-- Academic programs
CREATE TABLE IF NOT EXISTS AcademicPrograms (
    program_id INTEGER PRIMARY KEY,
    program_name TEXT NOT NULL UNIQUE,
    required_graduation_credits INTEGER NOT NULL
        CHECK (required_graduation_credits > 0)
);


-- Student accounts
CREATE TABLE IF NOT EXISTS Students (
    student_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    program_id INTEGER NOT NULL
        REFERENCES AcademicPrograms ON DELETE RESTRICT
);


-- Administrator accounts
CREATE TABLE IF NOT EXISTS Administrators (
    admin_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);


-- Available academic courses
CREATE TABLE IF NOT EXISTS Courses (
    course_id INTEGER PRIMARY KEY,
    course_code TEXT NOT NULL UNIQUE,
    course_name TEXT NOT NULL,
    credit_hours INTEGER NOT NULL CHECK (credit_hours > 0)
);


-- Prerequisite relationships between courses
CREATE TABLE IF NOT EXISTS CoursePrerequisites (
    course_id INTEGER REFERENCES Courses ON DELETE CASCADE,
    prerequisite_course_id INTEGER REFERENCES Courses ON DELETE CASCADE,

    PRIMARY KEY (course_id, prerequisite_course_id),
    CHECK (course_id <> prerequisite_course_id)
);


-- Academic semesters
CREATE TABLE IF NOT EXISTS Semesters (
    semester_id INTEGER PRIMARY KEY,
    semester_name TEXT NOT NULL,
    year INTEGER NOT NULL,

    UNIQUE (semester_name, year)
);


-- Registration periods for each semester
CREATE TABLE IF NOT EXISTS AddDropPeriods (
    period_id INTEGER PRIMARY KEY,
    semester_id INTEGER NOT NULL UNIQUE
        REFERENCES Semesters ON DELETE CASCADE,
    start_datetime TEXT NOT NULL,
    end_datetime TEXT NOT NULL,

    CHECK (end_datetime > start_datetime)
);


-- Student semester plans
CREATE TABLE IF NOT EXISTS SemesterPlans (
    plan_id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL
        REFERENCES Students ON DELETE CASCADE,
    semester_id INTEGER NOT NULL
        REFERENCES Semesters ON DELETE RESTRICT,
    created_date TEXT NOT NULL DEFAULT CURRENT_DATE,
    status TEXT NOT NULL DEFAULT 'Draft'
);


-- Course sections, schedules, and capacity
CREATE TABLE IF NOT EXISTS Sections (
    section_id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL
        REFERENCES Courses ON DELETE RESTRICT,
    semester_id INTEGER NOT NULL
        REFERENCES Semesters ON DELETE RESTRICT,
    section_number INTEGER NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    enrolled_count INTEGER NOT NULL DEFAULT 0
        CHECK (enrolled_count BETWEEN 0 AND capacity),
    day TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,

    CHECK (end_time > start_time),
    UNIQUE (course_id, semester_id, section_number)
);


-- Sections included in student semester plans
CREATE TABLE IF NOT EXISTS PlanItems (
    plan_item_id INTEGER PRIMARY KEY,
    plan_id INTEGER NOT NULL
        REFERENCES SemesterPlans ON DELETE CASCADE,
    section_id INTEGER NOT NULL
        REFERENCES Sections ON DELETE RESTRICT,

    UNIQUE (plan_id, section_id)
);


-- Student enrollments and academic grades
CREATE TABLE IF NOT EXISTS Enrollments (
    enrollment_id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL
        REFERENCES Students ON DELETE RESTRICT,
    section_id INTEGER NOT NULL
        REFERENCES Sections ON DELETE RESTRICT,
    registration_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'Active'
        CHECK (status IN ('Active', 'Dropped', 'Completed')),
    grade TEXT
);


-- Prevent duplicate active enrollments in the same section
CREATE UNIQUE INDEX IF NOT EXISTS active_enrollment
    ON Enrollments (student_id, section_id)
    WHERE status = 'Active';


-- Student requests submitted for administrator review
CREATE TABLE IF NOT EXISTS ReviewRequests (
    request_id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL
        REFERENCES Students ON DELETE RESTRICT,
    admin_id INTEGER
        REFERENCES Administrators ON DELETE SET NULL,
    request_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Approved', 'Rejected')),
    admin_comment TEXT
);

-- FR-21: course shortlist (unique per student)
CREATE TABLE IF NOT EXISTS CourseFavorites (
    student_id INTEGER NOT NULL REFERENCES Students ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES Courses ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (student_id, course_id)
);


-- FR-23: active waitlist, ordered by insertion ID
CREATE TABLE IF NOT EXISTS SectionWaitlist (
    waitlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES Students ON DELETE CASCADE,
    section_id INTEGER NOT NULL REFERENCES Sections ON DELETE CASCADE,
    joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, section_id)
);
CREATE INDEX IF NOT EXISTS waitlist_section_order
    ON SectionWaitlist(section_id, waitlist_id);


-- FR-24: private notification inbox
CREATE TABLE IF NOT EXISTS Notifications (
    notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES Students ON DELETE CASCADE,
    category TEXT NOT NULL CHECK (category IN ('Seat available', 'Review decision')),
    message TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS notification_student_order
    ON Notifications(student_id, notification_id DESC);
