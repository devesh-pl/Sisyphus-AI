"""Revision 2 DDL. Apply each statement inside the caller's migration transaction."""

SCHEMA = """
CREATE TABLE games(id TEXT PRIMARY KEY);
CREATE TABLE game_versions(game TEXT REFERENCES games, version INTEGER, PRIMARY KEY(game,version));
CREATE TABLE models(id TEXT PRIMARY KEY, family TEXT, digest TEXT, quantization TEXT);
CREATE TABLE model_configurations(id TEXT PRIMARY KEY, model TEXT REFERENCES models, data TEXT NOT NULL);
CREATE TABLE layout_families(id TEXT PRIMARY KEY);
CREATE TABLE layouts(id TEXT PRIMARY KEY, family TEXT NOT NULL REFERENCES layout_families, rows_json TEXT NOT NULL);
CREATE TABLE transformations(layout TEXT REFERENCES layouts, original TEXT, orientation TEXT, PRIMARY KEY(layout,original,orientation));
CREATE TABLE interventions(id TEXT PRIMARY KEY, definition TEXT NOT NULL);
CREATE TABLE experiments(id TEXT PRIMARY KEY, phase INTEGER NOT NULL, eligibility TEXT NOT NULL);
CREATE TABLE episodes(id TEXT PRIMARY KEY, experiment TEXT REFERENCES experiments, game TEXT, version INTEGER,
 layout TEXT REFERENCES layouts, configuration TEXT REFERENCES model_configurations, condition TEXT REFERENCES interventions,
 digest TEXT NOT NULL, source TEXT NOT NULL, outcome TEXT NOT NULL, data TEXT NOT NULL,
 FOREIGN KEY(game,version) REFERENCES game_versions);
CREATE INDEX episodes_filter ON episodes(game,source,outcome);
CREATE TABLE dataset_versions(id TEXT PRIMARY KEY, definition TEXT NOT NULL);
CREATE TABLE dataset_membership(dataset TEXT REFERENCES dataset_versions, episode TEXT REFERENCES episodes, PRIMARY KEY(dataset,episode));
CREATE TABLE validation_results(path TEXT PRIMARY KEY, episode TEXT, status TEXT NOT NULL, reason TEXT);
CREATE TABLE observations(episode TEXT REFERENCES episodes, boundary INTEGER, state_hash TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(episode,boundary));
CREATE TABLE decision_attempts(episode TEXT, boundary INTEGER, attempt INTEGER, status TEXT NOT NULL, data TEXT NOT NULL,
 PRIMARY KEY(episode,boundary,attempt), FOREIGN KEY(episode,boundary) REFERENCES observations);
CREATE TABLE transitions(episode TEXT, step INTEGER, action TEXT, pre_hash TEXT NOT NULL, post_hash TEXT NOT NULL, data TEXT NOT NULL,
 PRIMARY KEY(episode,step), FOREIGN KEY(episode,step) REFERENCES observations);
CREATE TABLE observable_features(episode TEXT,boundary INTEGER,data TEXT NOT NULL, PRIMARY KEY(episode,boundary),FOREIGN KEY(episode,boundary) REFERENCES observations);
CREATE TABLE solver_evaluations(episode TEXT,boundary INTEGER,data TEXT NOT NULL, PRIMARY KEY(episode,boundary),FOREIGN KEY(episode,boundary) REFERENCES observations);
CREATE TABLE alternative_actions(episode TEXT,boundary INTEGER,action TEXT,data TEXT NOT NULL, PRIMARY KEY(episode,boundary,action),FOREIGN KEY(episode,boundary) REFERENCES observations);
CREATE TABLE failure_events(episode TEXT REFERENCES episodes,event TEXT, step INTEGER NOT NULL, PRIMARY KEY(episode,event));
CREATE TABLE prediction_targets(episode TEXT,boundary INTEGER,horizon INTEGER,target TEXT,status TEXT NOT NULL,data TEXT NOT NULL,
 PRIMARY KEY(episode,boundary,horizon,target), FOREIGN KEY(episode,boundary) REFERENCES observations);
CREATE INDEX target_balance ON prediction_targets(target,horizon,status);
CREATE TABLE persistence_metrics(episode TEXT PRIMARY KEY REFERENCES episodes,data TEXT NOT NULL);
CREATE TABLE replay_records(episode TEXT PRIMARY KEY REFERENCES episodes,data TEXT NOT NULL);
CREATE TABLE resource_measurements(episode TEXT,boundary INTEGER,attempt INTEGER,seconds REAL NOT NULL,PRIMARY KEY(episode,boundary,attempt),
 FOREIGN KEY(episode,boundary,attempt) REFERENCES decision_attempts);
"""


def apply(db):
    """Avoid executescript's implicit commit during migrations."""
    for statement in SCHEMA.split(";"):
        if statement.strip():
            db.execute(statement)
