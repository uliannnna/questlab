-- QuestLab 1.1: SQLAlchemy-generated PostgreSQL DDL. Not a deployment log.


CREATE TABLE users (
	id SERIAL NOT NULL,
	email VARCHAR(254) NOT NULL,
	name VARCHAR(80) NOT NULL,
	password_hash TEXT NOT NULL,
	created_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (email)
)

;


CREATE TABLE ai_generations (
	id SERIAL NOT NULL,
	user_id INTEGER NOT NULL,
	kind VARCHAR(20) NOT NULL,
	model VARCHAR(100) NOT NULL,
	prompt TEXT NOT NULL,
	result JSON NOT NULL,
	input_tokens INTEGER,
	output_tokens INTEGER,
	duration_ms INTEGER NOT NULL,
	created_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;

CREATE INDEX ix_ai_generations_user_id ON ai_generations (user_id);


CREATE TABLE quests (
	id SERIAL NOT NULL,
	owner_id INTEGER NOT NULL,
	title VARCHAR(100) NOT NULL,
	description TEXT NOT NULL,
	prologue TEXT DEFAULT '' NOT NULL,
	epilogue TEXT DEFAULT '' NOT NULL,
	category VARCHAR(30) NOT NULL,
	minutes INTEGER NOT NULL,
	published BOOLEAN NOT NULL,
	archived BOOLEAN NOT NULL,
	code VARCHAR(16) NOT NULL,
	created_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(owner_id) REFERENCES users (id),
	UNIQUE (code)
)

;


CREATE TABLE sessions (
	token_hash VARCHAR(64) NOT NULL,
	user_id INTEGER NOT NULL,
	expires_at INTEGER NOT NULL,
	PRIMARY KEY (token_hash),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;


CREATE TABLE runs (
	id SERIAL NOT NULL,
	user_id INTEGER NOT NULL,
	quest_id INTEGER NOT NULL,
	current INTEGER NOT NULL,
	mistakes INTEGER NOT NULL,
	hinted_steps JSON NOT NULL,
	version INTEGER NOT NULL,
	started_at INTEGER NOT NULL,
	finished_at INTEGER,
	PRIMARY KEY (id),
	UNIQUE (user_id, quest_id),
	FOREIGN KEY(user_id) REFERENCES users (id),
	FOREIGN KEY(quest_id) REFERENCES quests (id)
)

;


CREATE TABLE steps (
	id SERIAL NOT NULL,
	quest_id INTEGER NOT NULL,
	position INTEGER NOT NULL,
	title VARCHAR(100) NOT NULL,
	question TEXT NOT NULL,
	answer VARCHAR(200) NOT NULL,
	hint TEXT NOT NULL,
	reveal TEXT DEFAULT '' NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (quest_id, position),
	FOREIGN KEY(quest_id) REFERENCES quests (id) ON DELETE CASCADE
)

;


CREATE TABLE attempts (
	id SERIAL NOT NULL,
	run_id INTEGER NOT NULL,
	step_id INTEGER NOT NULL,
	correct BOOLEAN NOT NULL,
	created_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(run_id) REFERENCES runs (id) ON DELETE CASCADE,
	FOREIGN KEY(step_id) REFERENCES steps (id)
)

;
