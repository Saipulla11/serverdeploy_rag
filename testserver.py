from flask import Flask, request, jsonify, send_file
from dotenv import load_dotenv
import os, uuid, threading, time
from ragflow_sdk import RAGFlow
import autoturn

app = Flask(__name__)
load_dotenv(".env")
ids={}


# rag_object = RAGFlow(api_key=os.getenv("API_KEY"), base_url=os.getenv("API_SERVER"))
# assistant = rag_object.list_chats(name="bot")[0]
# sname = str(datetime.datetime.now())
# session = assistant.create_session(sname)


def answering(content, id_):
    # start_time = datetime.datetime.now()
    # response = ""
                        
    # for ans in session.ask(content, stream=True):
    #     response += ans.content + '\n'
    time.sleep(3)
    ids[id_] = 'test1\ntest2'
    return                    
    


@app.route("/")
def main():
    id_ = str(uuid.uuid4())
    ids[id_] = 'registred'
    return jsonify(id_)
    

@app.route("/message/<string:message_id>", methods=["POST", 'GET'])
def get_message(message_id):
    if message_id not in ids:
        return jsonify({"error": "Invalid message ID"}), 404
    
    
    if request.method == 'POST':
        data = request.get_json()
        if not data:
            return jsonify("No json was sent"), 400
        
        message = data.get("message")
        if not message:
            return jsonify("No message was sent"), 400
        print(message)
        threading.Thread(target=answering, args=(message, message_id, )).start()
        ids[message_id] = 'thinking'
        return jsonify("Message was successfully sent"), 200
    
    elif request.method == 'GET':
        if ids[message_id] == 'thinking':
            return jsonify("validating"), 201
        else:
            return jsonify(ids[message_id]), 200


@app.route("/file/<string:message_id>", methods=["POST"])
def upload(message_id):
    if message_id not in ids:
        return jsonify({"error": "Invalid message ID"}), 404
    
    if 'file' not in request.files:
        return "No file uploaded", 400
    
    file = request.files['file']
    
    # Проверяем расширение файла
    if not file.filename.lower().endswith('.pdf'):
        return "Only PDF files are allowed", 400
    
    # Сохраняем файл временно
    input_file = f"temp_{message_id}.pdf"
    output_file = f"processed_{message_id}.pdf"
    
    file.save(input_file)
    
    try:
        autoturn.process_pdf_with_temp_files(input_file, output_file)
        # dataset = rag_object.list_datasets()[0]
        # with open('output_file.pdf', "rb") as f:
        #     dataset.upload_documents([{
        #                         "displayed_name": os.path.basename(f), 
        #                         "blob": f.read()
        #                     }])
        #     docs = dataset.list_documents()[0]
        #     dataset.async_parse_documents([docs.id])
        #     db = rag_object.get_dataset("db")
        #     while (db.list_documents()[0].progress != 1):
        #             db = rag_object.get_dataset("db")
        #             time.sleep(0.5)
        #             if db.list_documents()[0].status:
        #                 pass
                
    
    except Exception as e:
        if os.path.exists(input_file):
            os.remove(input_file)
        if os.path.exists(output_file):
            os.remove(output_file)
        return f"Error processing file: {str(e)}", 500

if __name__ == '__main__':
    app.run(
        host=os.getenv("SERVER_ADRESS"),
        port=os.getenv("PORT"),
        debug=True)
