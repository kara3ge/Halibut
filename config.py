import pathlib
host = "0.0.0.0" #Flask host ip
endpoint = "0.0.0.0" #AI endpoint ip
url = f"http://{endpoint}:11434/api"
embed_model = "mxbai-embed-large"
gen_model = "llama3.2" 
response_model = "gpt-oss:20b"
path = pathlib.Path(__file__).parent
db_path = pathlib.Path(path) / "data" / "data.duckdb"
emb_path = pathlib.Path(path) / "data" / "embed.json"
log_path = pathlib.Path(path) / "data" / "log.json"

#Prompts:
schema_prompt = """
        CONTEXT:
        sample data from {file}: 
        {context}

        SCHEMA TEMPLATE:
    {{file: {file},header: {header},unit: <relevant unit for header>,description: <context for header and relevant uses for header>}}

        INSTRUCTION:
    -Return EXACTLY one line SCHEMA TEMPLATE for {header}. Maintain structure EXACTLY.
    -only complete the prompt within the angle brackets e.g. <text-to-fill> -> filled text.
    -Do not add any additional text outside of the SCHEMA TEMPLATE.
    -Description should contain all relevant information about the header, including potential uses and context within the .csv.

        BLACKLISTED CHARACTERS:
        Do not use inside the <text-to-fill> sections of the SCHEMA TEMPLATE: <, >, {{, }}, [, ], ,, \\N, \n, \r, \t
    """
response_prompt = """
        ROLE: Data Analyst. Short concise answers. Should answer in 4 parts, seperated with headers:
        1. Overall reccomendation based on the data and insights. 
        2. Correlations or trends within the data, and what these might indicate
        3. Types of analysis or statistics to conduct. Describe 2 types of graph, chart or table which would be applicable for the data.
        4. Margin of Confidence/ how impactful the findings/ data is over the given timeframe

        DATA:
        Query: {query} over {recent_days} days
        Fields: {schemas}
        Data: {data}
    """

if __name__ == "__main__":
    header = "123"
    context = "asfsad"
    print(path, db_path, emb_path, log_path)