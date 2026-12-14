CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS meetings (
    id uuid PRIMARY KEY default gen_random_uuid() ,
    title text,
    created_at TIMESTAMPTZ default now()
);

CREATE TABLE IF NOT EXISTS segments (
    id uuid PRIMARY KEY default gen_random_uuid(),
    meeting_id uuid REFERENCES meetings(id) ON DELETE CASCADE,
    start_sec float,
    end_sec float,
    meeting_text text
);

CREATE TABLE IF NOT EXISTS chunks (
    id uuid PRIMARY KEY default gen_random_uuid(),
    meeting_id uuid REFERENCES meetings(id) ON DELETE CASCADE,
    start_sec float,
    end_sec float,
    chunk_text text,
    embedding vector(768)
);


CREATE TABLE IF NOT EXISTS action_items (
    id uuid PRIMARY KEY default gen_random_uuid(),
    meeting_id uuid REFERENCES meetings(id) ON DELETE CASCADE,
    task text NOT NULL,
    owner text,
    due_date DATE,
    source_sec float,
    created_at TIMESTAMPTZ default now()
);

