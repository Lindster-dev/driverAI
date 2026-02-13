-- =============================================================================
-- DriverAI - Script para criar tabelas no PostgreSQL/PostGIS
-- Execute: psql -U lindster -d instrutor_app -f scripts/create_tables.sql
-- Ou via Docker: docker exec -i instrutor_db psql -U lindster -d instrutor_app < scripts/create_tables.sql
-- =============================================================================

-- Habilitar extensão PostGIS (necessária para geography/Point)
CREATE EXTENSION IF NOT EXISTS postgis;

-- =============================================================================
-- core_user
-- =============================================================================
CREATE TABLE IF NOT EXISTS core_user (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    password VARCHAR(128) NOT NULL,
    last_login TIMESTAMP WITH TIME ZONE NULL,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    first_name VARCHAR(150) NOT NULL DEFAULT '',
    last_name VARCHAR(150) NOT NULL DEFAULT '',
    is_staff BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    date_joined TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    email VARCHAR(254) NOT NULL UNIQUE,
    user_type VARCHAR(10) NOT NULL,
    phone VARCHAR(20) NOT NULL DEFAULT '',
    avatar VARCHAR(100) NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_core_user_email ON core_user(email);
CREATE INDEX IF NOT EXISTS idx_core_user_user_type ON core_user(user_type);

-- =============================================================================
-- core_instructor_profile
-- =============================================================================
CREATE TABLE IF NOT EXISTS core_instructor_profile (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES core_user(id) ON DELETE CASCADE,
    bio TEXT NOT NULL DEFAULT '',
    cnh_category VARCHAR(2) NOT NULL,
    hourly_rate DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    location geography(Point, 4326) NULL,
    rating_avg DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    CONSTRAINT chk_rating_avg CHECK (rating_avg >= 0 AND rating_avg <= 5)
);

CREATE INDEX IF NOT EXISTS idx_core_instructor_profile_user ON core_instructor_profile(user_id);
CREATE INDEX IF NOT EXISTS idx_core_instructor_profile_location ON core_instructor_profile USING GIST(location);

-- =============================================================================
-- core_instructor_availability
-- =============================================================================
CREATE TABLE IF NOT EXISTS core_instructor_availability (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    instructor_id UUID NOT NULL REFERENCES core_instructor_profile(id) ON DELETE CASCADE,
    day_of_week SMALLINT NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    CONSTRAINT unique_instructor_day UNIQUE (instructor_id, day_of_week),
    CONSTRAINT chk_day_of_week CHECK (day_of_week >= 0 AND day_of_week <= 6)
);

CREATE INDEX IF NOT EXISTS idx_core_instructor_availability_instructor ON core_instructor_availability(instructor_id);

-- =============================================================================
-- core_lesson
-- =============================================================================
CREATE TABLE IF NOT EXISTS core_lesson (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES core_user(id) ON DELETE CASCADE,
    instructor_id UUID NOT NULL REFERENCES core_instructor_profile(id) ON DELETE CASCADE,
    scheduled_at TIMESTAMP WITH TIME ZONE NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'PENDING',
    price_at_booking DECIMAL(10, 2) NOT NULL,
    pickup_address VARCHAR(255) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_core_lesson_student ON core_lesson(student_id);
CREATE INDEX IF NOT EXISTS idx_core_lesson_instructor ON core_lesson(instructor_id);
CREATE INDEX IF NOT EXISTS idx_core_lesson_status ON core_lesson(status);
CREATE INDEX IF NOT EXISTS idx_core_lesson_scheduled_at ON core_lesson(scheduled_at);

-- =============================================================================
-- core_review
-- =============================================================================
CREATE TABLE IF NOT EXISTS core_review (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lesson_id UUID NOT NULL UNIQUE REFERENCES core_lesson(id) ON DELETE CASCADE,
    rating SMALLINT NOT NULL,
    comment TEXT NOT NULL DEFAULT '',
    CONSTRAINT chk_rating CHECK (rating >= 1 AND rating <= 5)
);

CREATE INDEX IF NOT EXISTS idx_core_review_lesson ON core_review(lesson_id);

-- =============================================================================
-- core_transaction
-- =============================================================================
CREATE TABLE IF NOT EXISTS core_transaction (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lesson_id UUID NOT NULL REFERENCES core_lesson(id) ON DELETE CASCADE,
    gateway_id VARCHAR(255) NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(10) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_core_transaction_lesson ON core_transaction(lesson_id);
CREATE INDEX IF NOT EXISTS idx_core_transaction_status ON core_transaction(status);

-- =============================================================================
-- Tabelas de controle do Django (para migrations futuras)
-- =============================================================================
-- Nota: Se você usar python manage.py migrate depois, o Django criará
-- a tabela django_migrations. O script acima cria as tabelas do app core.
-- Se preferir usar apenas Django: instale GDAL (brew install gdal) e execute
-- python manage.py makemigrations core && python manage.py migrate
