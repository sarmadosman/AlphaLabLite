import json
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import runners.executor as executor
import backend.db as db


def execute_script(script):
    run_id = str(uuid.uuid4())
    database = db.Database()
    database.connect()

    try:
        database.add_run(run_id, script)
        results = executor.execute(script)

        for label, data in results.items():
            database.add_series(label, run_id, json.dumps(data))

        database.finish_run(run_id)
        return run_id
    except Exception as error:
        database.fail_run(run_id, str(error))
        raise


def view_items(run_id, items):
    database = db.Database()
    database.connect()

    output = {}
    for item in items:
        data = database.get_series(run_id, item)
        if data is not None:
            output[item] = json.loads(data)

    return output


class AlphaLabLiteHandler(BaseHTTPRequestHandler):
    # Handles POST /execute (run a script) and GET /view/{id} (retrieve stored series)

    def do_POST(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path != "/execute":
            self.send_json({"error": "Not found"}, status=404)
            return

        try:
            body = self.read_json_body()
            script = body["script"]
            if script and not script.endswith("\n"):
                script += "\n"
            run_id = execute_script(script)
        except KeyError:
            self.send_json({"error": "Missing required field: script"}, status=400)
            return
        except Exception as error:
            self.send_json({"error": str(error)}, status=400)
            return

        self.send_json({
            "message": "Script successfully executed",
            "result": run_id,
        })

    def do_GET(self):
        parsed_url = urlparse(self.path)

        if not parsed_url.path.startswith("/view/"):
            self.send_json({"error": "Not found"}, status=404)
            return

        run_id = parsed_url.path.removeprefix("/view/")
        query = parse_qs(parsed_url.query)
        items = query.get("items", [])

        if not run_id:
            self.send_json({"error": "Missing run ID"}, status=400)
            return

        if not items:
            self.send_json({"error": "At least one items query parameter is required"}, status=400)
            return

        self.send_json(view_items(run_id, items))

    def read_json_body(self):
        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length)

        if not raw_body:
            return {}

        return json.loads(raw_body)

    def send_json(self, payload, status=200):
        response = json.dumps(payload).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


def main():
    server = HTTPServer(("127.0.0.1", 8000), AlphaLabLiteHandler)
    print("REST API running at http://127.0.0.1:8000")
    server.serve_forever()


if __name__ == "__main__":
    main()
