import sys, requests, os, html, time
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QTextEdit, QLineEdit, QPushButton,
    QFileDialog
)
from PyQt6.QtCore import QTimer, Qt, QObject, pyqtSignal
from PyQt6.QtGui import QTextCursor
from dotenv import load_dotenv

load_dotenv(".env")

server=f'http://{os.getenv("SERVER_ADRESS")}:{os.getenv("PORT")}'
print("Попытка подключиться на сервер -", server)

session = requests.Session()
session.trust_env = False

class ChatWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Бот-Чат с RAGFlow")
        self.setGeometry(100, 100, 600, 500)
     
        self.communication_timer = QTimer()
        self.communication_timer.start(100)
        
        self.init_ui()
        
    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        self.uuid = session.get(server, timeout=3).json()
        print(self.uuid)
        
        self.message_display = QTextEdit()
        self.message_display.setReadOnly(True)
        self.message_display.setAcceptRichText(True)
        self.message_display.setStyleSheet("""
            QTextEdit {
                font-size: 14px;
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 10px;
            }
        """)
        layout.addWidget(self.message_display)
        
        self.upload_button = QPushButton("Загрузить файл")
        self.upload_button.setStyleSheet("""
            QPushButton {
                font-size: 14px;
                padding: 8px 15px;
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.upload_button.clicked.connect(self.file_choose)
        layout.addWidget(self.upload_button)
        
        input_layout = QHBoxLayout()
        layout.addLayout(input_layout)
        
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Введите сообщение...")
        self.message_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 5px;
            }
        """)
        input_layout.addWidget(self.message_input)
        
        self.send_button = QPushButton("Отправить")
        self.send_button.setStyleSheet("""
            QPushButton {
                font-size: 14px;
                padding: 8px 15px;
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.send_button.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_button)
        
        button_height = 40
        self.upload_button.setFixedHeight(button_height)
        self.send_button.setFixedHeight(button_height)
        
        self.message_input.returnPressed.connect(self.send_message)
        self.thinking_timer = QTimer()
        self.thinking_timer.timeout.connect(self.update_thinking_animation)
        
        # Таймер для проверки ответа от сервера
        self.response_timer = QTimer()
        self.response_timer.timeout.connect(self.check_server_response)
        
        self.thinking_phases = ["|", "/", "—", "\\"]
        self.thinking_phase = 0
        self.current_response = ""
        self.response_in_progress = False
        self.bot_message_started = False
        self.last_processed_position = 0
        
    def update_thinking_animation(self):
        if not self.response_in_progress:
            return
            
        self.thinking_phase = (self.thinking_phase + 1) % len(self.thinking_phases)
        symbol = self.thinking_phases[self.thinking_phase]
        
        block = self.message_display.document().findBlockByLineNumber(self.thinking_line)
        cursor = QTextCursor(block)
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        
        cursor.removeSelectedText()
        cursor.insertHtml(f"<div style='color: #27ae60; margin: 5px 0;'><b>Бот:</b> думает {symbol}</div>")
    
        
    def send_message(self):
        message = self.message_input.text().strip()
        if message and not self.response_in_progress:
            self.message_input.setEnabled(False)
            self.message_input.setPlaceholderText("Бот обрабатывает ваш запрос...")
            
            self.display_user_message(message)
            self.message_input.clear()
            
            self.show_thinking_indicator()
            self.response_in_progress = True
            self.current_response = ""
            self.bot_message_started = False
            self.last_processed_position = 0
            
            s = session.post(f"{server}/message/{self.uuid}", json={
                "message": f"{message}"
            })
            print(s.json())
            self.response_timer.start(500)
            
    def check_server_response(self):
        try:
            s = session.get(f"{server}/message/{self.uuid}", timeout=5)
            
            if s.status_code == 200:
                self.response_timer.stop()
                self.thinking_timer.stop()
                self.response_in_progress = False
                self.message_input.setEnabled(True)
                self.message_input.setPlaceholderText("Введите сообщение...")
                
                print(s.json())
                self.display_bot_message(str(s.json()))
                
            elif s.status_code == 201:
                pass
                
            else:
                self.response_timer.stop()
                self.thinking_timer.stop()
                self.response_in_progress = False
                self.message_input.setEnabled(True)
                self.message_input.setPlaceholderText("Введите сообщение...")
                self.handle_error(f"Ошибка сервера: {s.status_code}")
                
        except Exception as e:
            self.response_timer.stop()
            self.thinking_timer.stop()
            self.response_in_progress = False
            self.message_input.setEnabled(True)
            self.message_input.setPlaceholderText("Введите сообщение...")
            self.handle_error(f"Ошибка соединения: {str(e)}")
    
    def display_bot_message(self, message):
        escaped_message = html.escape(message)
        block = self.message_display.document().findBlockByLineNumber(self.thinking_line)
        cursor = QTextCursor(block)
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        cursor.removeSelectedText()
        cursor.insertHtml(f"<div style='color: #27ae60; margin: 5px 0;'><b>Бот:</b> </div> {escaped_message}")
    
    def handle_error(self, error_message):
        print(f"Error: {error_message}")
        block = self.message_display.document().findBlockByLineNumber(self.thinking_line)
        cursor = QTextCursor(block)
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        cursor.removeSelectedText()
        cursor.insertHtml(f"<div style='color: #e74c3c; margin: 5px 0;'><b>Ошибка:</b> {html.escape(error_message)}</div>")
    
    def show_thinking_indicator(self):
        self.thinking_phase = 0
        self.message_display.append("<div style='color: #27ae60; margin: 5px 0;'><b>Бот:</b> думает ")
        self.thinking_line = self.message_display.document().lineCount() - 1
        self.thinking_timer.start(150)
    
    def display_user_message(self, message):
        escaped_message = html.escape(message)
        self.message_display.append(f"<div style='color: #2c3e50; margin: 5px 0;'><b>Вы:</b> {escaped_message}</div>")    
    
    def file_choose(self):
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        
        file_path = filedialog.askopenfilename(
            title="Выберите файл",
            filetypes=[("PDF файлы", "*.pdf*")]
        )
        
        if file_path:
            print(f"Выбран файл: {file_path}")
            try:
                with open(file_path, 'rb') as f:
                    files = {'file': (os.path.basename(file_path), f, 'application/pdf')}
                    s = session.post(f"{server}/file/{self.uuid}", files=files, timeout=30)
                
                if s.status_code == 200:
                    self.message_display.append(f"<span style='color: #2196F3;'>✓ Файл {os.path.basename(file_path)} успешно обработан и скачан</span>")
                else:
                    self.handle_error(f"Ошибка при обработке файла: {s.status_code}")
            except Exception as e:
                self.handle_error(f"Ошибка при загрузке файла: {str(e)}")
            return file_path
        
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ChatWindow()
    window.show()
    sys.exit(app.exec())