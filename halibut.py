import flask
import schema_api as schema_api
import config
import db_interface as db_interface
import sys
import json
import time
import hashlib

app = flask.Flask(__name__)

@app.route("/")
def home():
    return flask.render_template("home.html")

#Generate response to a request, and updates log.
#methods take precision, max and recent days for params, but these are currently not implimented.
#days particularly has an issue, as not all datasets have date or may be handled differently
@app.route("/api/call", methods=["POST"])
def api_call():
    query = flask.request.data.decode("utf-8")
    print("Request: ", query)
    fields = schema_api.search_embed(query)
    response = schema_api.generate_result(query, fields, 120)
    print("Reponse: ", response)
    with config.log_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
        entry={}
        entry["time"] = time.ctime()
        entry["query"] = query 
        entry["fields"] = {}
        for field, precision in fields:
            entry["fields"][field] = precision
        entry["response"] = response
        data.append(entry)
    
    config.log_path.write_text(json.dumps(data, indent = 2, ensure_ascii=False), encoding="utf-8")
    return response

#list_uploads() returns a list of tables in database, to update the visual list
@app.route("/uploads/list", methods=["GET"])
def list_uploads():
    files = db_interface.ls_files()
    return flask.jsonify(files)
           
#csv_import takes in tubular .csv datasets (IO stream objs) from Flask and processes them.
#I actually dont understand exactly how this upload is handled, but it works.
@app.route("/api/upload", methods=["POST"])
def csv_import():
    files = flask.request.files.getlist("files[]")
    print(f"Loading {len(files)} files...")
    for file in files:
        file_name = file.filename
        print("\tUploading:", file_name)
        tmp_path = db_interface.create_tmp_file(file)
        headers, contents = db_interface.load_file(tmp_path, file_name)
        db_interface.delete_tmp_file(tmp_path)
        
        context = dict(zip(headers, contents))
        data = {}
        count = 0
        total = len(context)
        for header in headers:
            count += 1
            print(f"\t{file_name}...Processing header: {header} {count} / {total}")
            schema = schema_api.generate_schema(header, context, file_name)
            embed = schema_api.generate_embed(schema, file_name)
            hash = hashlib.sha256(str(embed).encode()).hexdigest()
            data[hash] = {"schema":schema, "embed":embed}
            print(f"\t{file_name}...Completed header: {header}")
        print("\tCompleted", file_name)
        
        #update embedding file
        old_data = json.loads(config.emb_path.read_text(encoding="utf-8"))
        data = old_data | data 
        config.emb_path.write_text(json.dumps(data, indent = 2, ensure_ascii=False), encoding="utf-8")
        print("________________________________\nComplete")
    return "success"

if __name__ == "__main__":
    try:
        if sys.argv[1]=="-flush":
            db_interface.data_wipe()
    except IndexError:
        pass
    app.run(host=config.host, port=5000, debug=True)