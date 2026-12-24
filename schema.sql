CREATE TABLE users (
 id serial PRIMARY KEY, login text NOT NULL UNIQUE,
 pw text NOT NULL, role text NOT NULL CHECK(role IN ('Аналитик','ЛПР','Эксперт')));
CREATE TABLE projects (
 id serial PRIMARY KEY, uid int NOT NULL REFERENCES users, name text NOT NULL,
 settings jsonb NOT NULL DEFAULT '{}', created timestamptz DEFAULT now());
CREATE TABLE runs (
 id serial PRIMARY KEY, pid int NOT NULL REFERENCES projects ON DELETE CASCADE,
 source text NOT NULL, license text NOT NULL, dataset jsonb NOT NULL, digest text NOT NULL,
 metrics jsonb NOT NULL, artifact text, created timestamptz DEFAULT now());
CREATE TABLE decisions (
 id serial PRIMARY KEY, rid int NOT NULL REFERENCES runs ON DELETE CASCADE,
 inputs jsonb NOT NULL, results jsonb NOT NULL, created timestamptz DEFAULT now());
CREATE INDEX project_users ON projects(uid);
CREATE INDEX experiments ON runs(pid,created);
CREATE INDEX forecasts ON decisions(rid);
