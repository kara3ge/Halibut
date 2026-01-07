
#push uploaded files into flask instance memory. Triggered on "reload"
import duckdb
import config
import tempfile
from werkzeug.datastructures import FileStorage
from pathlib import Path

def create_tmp_file(file: FileStorage):
        filename = file.filename.strip(".csv")
        print("Saving tmp:", filename)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
            file.save(tmp.name)
            path = Path(tmp.name)
            return path

def delete_tmp_file(path: Path):
    print("Deleting tmp:", path.name)    
    path.unlink()
    return "success"

def load_file(path: Path, name:str):
    name = name.strip(".csv")
    print("Loading tmp to db:", path.name, name)
    with duckdb.connect(config.db_path) as con:
        #remove existing copy if exists
        con.execute(f"DROP TABLE IF EXISTS \"{name}\"")
        #create new table with existing
        con.execute(f"""
            CREATE TABLE "{name}" AS
            SELECT *, '{config.db_path}' AS source_file
            FROM read_csv_auto('{path}');
            """)
    #Not really related to function, returns sample here for better flow.
    with path.open(encoding = "utf-8") as f:
        headers = f.readline().split(",")
        contents = f.readline().split(",")

    return headers, contents

def pull_fields(file_name:str, field:tuple, days:int= 30):
    out = ""
    with duckdb.connect(config.db_path) as con: #ORDER BY date should be in the fetchall(), but not all fields have date. TO resolve.
        row = con.execute(f"""
        SELECT '{field}'
        FROM '{file_name}'
        LIMIT '{days}'
    """).fetchall()
        print(field + " Retreived from data")
        row = f"""
        File: '{file_name}',
        Field: '{field}',
        Data: '{row}'
        """
        out += row
    return out

def ls_files():
    with duckdb.connect(config.db_path) as con: #ORDER BY date should be in the fetchall(), but not all fields have date. TO resolve.
       tables = con.execute(f"""
        SHOW TABLES;
        """).fetchall()
    return tables
    
def data_wipe():
    confirm = input("WIPING DATA: Y to confirm...")
    if confirm == "Y":
        config.db_path.unlink()
        duckdb.connect(config.db_path).close()
        config.emb_path.write_text("{}", encoding = "utf-8")
    else:
        print("wipe cancelled.")

if __name__=="__main__":
    data_wipe()