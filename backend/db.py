import sqlite3

class Database:

    db_path: str
    conn: sqlite3.Connection

    def __init__(self, db_path="alphalab_lite.db"):
        self.db_path = db_path
        self.conn = None

    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        self._create_tables()

    def _create_tables(self):
        sql = """
        CREATE TABLE IF NOT EXISTS runs(
        run_id TEXT PRIMARY KEY NOT NULL,
        script TEXT NOT NULL, 
        status TEXT NOT NULL, 
        error_message TEXT
        );
        """

        self.conn.execute(sql)

        sql = """
        CREATE TABLE IF NOT EXISTS series (
        label TEXT NOT NULL, 
        run_id TEXT NOT NULL, 
        data TEXT NOT NULL, 
        PRIMARY KEY (run_id, label), 
        FOREIGN KEY (run_id) REFERENCES runs(run_id)
        );
        """

        self.conn.execute(sql)
        self.conn.commit()

        
    def add_series(self, label, run_id, data):
        sql = """
        INSERT INTO series VALUES(?, ?, ?)"""

        self.conn.execute(sql, (label, run_id, data))
        self.conn.commit()

    def get_series(self, run_id, label):
        sql = """
        SELECT data FROM series WHERE run_id = ? AND label = ?"""

        cursor = self.conn.execute(sql, (run_id, label))
        result = cursor.fetchone()

        if result:
            return result[0]
        return None
        
    def add_run(self, run_id, script, status="running", error_message=None):
        sql = """
        INSERT INTO runs VALUES(?, ?, ?, ?)"""

        self.conn.execute(sql, (run_id, script, status, error_message))
        self.conn.commit()

    def finish_run(self, run_id): 
        sql = """
        UPDATE runs SET status = 'finished' WHERE run_id = ?
        """
        self.conn.execute(sql, (run_id,))
        self.conn.commit()

    def get_run(self, run_id):
        sql = """
        SELECT * FROM runs WHERE run_id = ?
        """

        cursor = self.conn.execute(sql, (run_id,))
        result = cursor.fetchone()
        if result:
            return {
                "run_id": result[0],
                "script": result[1],
                "status": result[2],
                "error_message": result[3],
            }
        return None

    def fail_run(self, run_id, error_message):
        sql = """
        UPDATE runs SET status ='failed', 
        error_message = ? WHERE run_id = ?
        """
        self.conn.execute(sql, (error_message, run_id))
        self.conn.commit()
    
    def clear(self):
        self.conn.execute("DELETE FROM series;")
        self.conn.execute("DELETE FROM runs;")
        self.conn.commit()