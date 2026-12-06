CREATE TABLE app_user (
    user_id   integer PRIMARY KEY,
    username  varchar(100) NOT NULL UNIQUE,
    email     varchar(255) NOT NULL UNIQUE
);

CREATE TABLE exercise (
    exercise_id integer PRIMARY KEY,
    name        varchar(150) NOT NULL,
    equipment   varchar(150)
);

CREATE TABLE exercise_muscle_group (
    exercise_id  integer NOT NULL REFERENCES exercise(exercise_id) ON DELETE CASCADE,
    muscle_group varchar(100) NOT NULL,
    PRIMARY KEY (exercise_id, muscle_group)
);

CREATE TABLE workout_routine (
    routine_id    integer PRIMARY KEY,
    name          varchar(150) NOT NULL,
    creation_date date NOT NULL,
    user_id       integer NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE
);

CREATE TABLE routine_exercise (
    routine_id     integer NOT NULL REFERENCES workout_routine(routine_id) ON DELETE CASCADE,
    exercise_id    integer NOT NULL REFERENCES exercise(exercise_id) ON DELETE CASCADE,
    exercise_order integer NOT NULL CHECK (exercise_order > 0),
    target_sets    integer NOT NULL CHECK (target_sets > 0),
    target_reps    integer NOT NULL CHECK (target_reps > 0),
    PRIMARY KEY (routine_id, exercise_id)
);

CREATE TABLE workout_session (
    session_id   integer PRIMARY KEY,
    workout_date date NOT NULL,
    notes        text,
    routine_id   integer REFERENCES workout_routine(routine_id) ON DELETE SET NULL,
    user_id      integer NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE
);

CREATE TABLE workout_set (
    set_id      integer PRIMARY KEY,
    reps        integer NOT NULL CHECK (reps > 0),
    weight      numeric(8,2) NOT NULL CHECK (weight >= 0),
    session_id  integer NOT NULL REFERENCES workout_session(session_id) ON DELETE CASCADE,
    exercise_id integer NOT NULL REFERENCES exercise(exercise_id)
);
