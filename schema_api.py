import requests
import json
import config
import re
from werkzeug.datastructures import FileStorage
from pathlib import Path
import numpy as np
import db_interface
import hashlib

#Generates a schema for a prompt(header)
def generate_schema(header:str, context: str, file: str):
    print(f"\t\tGenerating schema for {file}\\header: {header}")
    #Recursively runs till output passes verify_schema, then returns schema:str to generate_schema
    def ollama_call(prompt: str, file:str):
        response = requests.post(
            config.url + "/generate",
            json={"model": config.gen_model, "prompt": prompt}
        )
        data = response.text.split("\n")
        content, meta = data[:-1], data[-1]

        for i in range(len(content)):
            content[i] = json.loads(content[i])["response"]
        content = "".join(content).strip()
        if not verify_schema(content):
            print(f"\t\t{file}Schema failed: reloading")
            content = ollama_call(prompt, file)  #recursively call till matches regex
        return content
    #pass condition for ollama_call
    def verify_schema(schema):
        pattern = pattern = r"""
    \{                 # opening {
    \s*file:\s*([^,]+), # capture everything until comma after file:
    \s*header:\s*([^,]+), # capture header value
    \s*unit:\s*([^,]+),   # capture unit
    \s*description:\s*(.+?) # capture description until }
    \}
    """
        match = re.search(pattern, schema, re.VERBOSE)
        return True if match else False

    try:
        schema = ollama_call(config.schema_prompt.format(file = file, header = header, context = context), file) 
    except requests.exceptions.ConnectionError:
        return "Error: Could not connect to the Ollama server."
    except requests.exceptions.Timeout:
        return "Error: Request to Ollama server timed out"
    except requests.exceptions.JSONDecodeError:
        return "Error: Error parsing JSON response from Ollama server."
    except Exception as e:
        return f"Error: An unexpected error occurred: {str(e)}"
    print(f"Completed schema for {file}\\header: {header}." )
    return schema

#Generate an embed for a prompt(schema). File is only for console messages.
#Returns an array of floats.
def generate_embed(schema:str, file = "__query__"):
    print(f"\t\t{file}Embedding Generation Started")
    try:
        response = requests.post(
            f'{config.url}/embeddings',
            json={"model": config.embed_model, "prompt": schema}
        )

        data = response.text
        data = json.loads(data)
    
        embed = data["embedding"]

    except requests.exceptions.ConnectionError:
        return "Error: Could not connect to the Ollama server."
    except requests.exceptions.Timeout:
        return "Error: Request to Ollama server timed out"
    except requests.exceptions.JSONDecodeError:
        return "Error: Error parsing JSON response from Ollama server."
    except Exception as e:
        return f"An unexpected error occurred: {str(e)}"
    print(f"\t\t{file}Embedding Generation Completed")
    return embed

#Searches embed.json for most relevant fields to the query.
#Returns a list of up to <max> (field, similarity) pairs, where similarity>precision
#Can return a null List if generate_embed fails
def search_embed(query, precision = 0.5, max=5):
    def cosine_similarity(vec1, vec2): 
        dot_product = np.dot(vec1, vec2)
        norm_vec1 = np.linalg.norm(vec1)
        norm_vec2 = np.linalg.norm(vec2)
        if norm_vec1 == 0 or norm_vec2 == 0:
            return 0.0
        return dot_product / (norm_vec1 * norm_vec2)
    print("\t\tGenerating embedding for query.")
    query_embed = generate_embed(query)

    similarity_dict = {}

    with config.emb_path.open(encoding='utf-8') as f:
        js = json.load(f)
        for data in js.values():
            schema = data["schema"]
            embed = data["embed"]
            try:
                embed = np.array([float(x) for x in embed])
            except ValueError:
                print("errorStr", embed)
                return[("","")]
            similarity = cosine_similarity(query_embed, embed)
            similarity_dict[schema] = similarity
            #print(schema, similarity)

        #get top n keys(schemas)
        sorted_schemas = dict(sorted(similarity_dict.items(), key=lambda item:item[1]))
        top_schemas = [(schema, sorted_schemas[schema]) for schema in sorted_schemas if sorted_schemas[schema]>precision]
    print(f"\t\tFound {len(top_schemas)} relevant results for query.")
    return top_schemas[:max] if len(top_schemas)>max else top_schemas     

#Provides an analysis result based on a user query and recent days filter.
#recent_days actually refers to number of rows. more details in db_interface.pull_fields.
#returns String
def generate_result(query:str, schemas:list, recent_days:int):
    #Get Schema data in a list
    header_pattern = r"header:\s*'?(.*?)'?\s*,\s*unit:"
    file_pattern = r"file:\s*'?(.*?)'?\s*,\s*header:"
    print("\t\tFetching relevant Data")
    if len(schemas)==0:
        return "Error: no relevant fields."
    for schema, precision in schemas:
        field = re.search(header_pattern, schema).group(1)
        file = re.search(file_pattern, schema).group(1).strip(".csv")
        data = db_interface.pull_fields(file, field, recent_days)
    print("\t\tAnalyzing retrived Data Fields.")
    prompt = config.response_prompt.format(query=query, recent_days=recent_days, schemas=schemas, data=data)
    try:
        response = requests.post(
            config.url + "/generate",
            json={"model": config.response_model, "prompt": prompt}
        )

        data = response.text.split("\n")
        content, meta = data[:-1], data[-1]

        for i in range(len(content)):
            content[i] = json.loads(content[i])["response"]

        content = "".join(content).strip()#split by double newlines, format to csv
        print("\t\tAnalysis Completed.")
        return content
        
    except requests.exceptions.ConnectionError:
        return "Error: Could not connect to the Ollama server."
    except requests.exceptions.Timeout:
        return "Error: Request to Ollama server timed out"
    except requests.exceptions.JSONDecodeError:
        return "Error: Error parsing JSON response from Ollama server."
    except Exception as e:
        return f"An unexpected error occurred: {str(e)}"
if __name__ == "__main__":
    pass
    