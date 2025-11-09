import ast
import re

import threading
import time

import websocket
from collections import deque

from PyQt5 import uic
from PyQt5.QtCore import Qt, QProcess, QEvent, QThread, pyqtSignal, QTimer
from PyQt5.QtWidgets import QLabel, QDialog, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QHeaderView, QTableWidgetItem, QTableWidget
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import QByteArray

class WebSocketClient(QThread):
    # data_received = pyqtSignal()

    def __init__(self, type_name):
        super(WebSocketClient, self).__init__()
        self.lock = threading.Lock()
        self.type_name = type_name
        self.url = f"ws://10.1.125.156:8888/websocket/monitorServer?username={type_name}"
        self.ws = None
        self.buffer = deque(maxlen=1)  # 只存最新的一帧
        self.is_connected = False

    def on_message(self, ws, message):
        if isinstance(message, bytes):
            with self.lock:
                self.buffer.clear()  # 丢弃旧帧
                self.buffer.append(message)  # 保留最新帧
        else:
            print(f"[{self.type_name}] 收到文本消息：{message}")

    def on_error(self, ws, error):
        print("WebSocket6 error:", error)
        self.is_connected = False

    def on_close(self, ws, close_status_code, close_msg):
        print(f"WebSocket6 closed with code: {close_status_code}, message: {close_msg}")
        self.is_connected = False
        print("3s 后尝试重连...")
        time.sleep(3)
        self.retry_connection()

    def on_open(self, ws):
        print("WebSocket6 connection opened")
        self.is_connected = True

    def send_data(self, data):
        with self.lock:
            if self.ws:
                self.ws.send(data)

    def connect(self):
        if self.ws:
            self.ws.close()  # 确保之前的连接已关闭

        self.ws = websocket.WebSocketApp(
            self.url,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )
        self.ws.on_open = self.on_open

        self.ws.run_forever()

    def retry_connection(self):
        if not self.is_connected:
            self.connect()
        # if self.is_connected:
        #     print("连接成功!")
        # else:
        #     print("连接失败!")


    def run(self):
        self.retry_connection()
        for i in range(10):
            if self.is_connected:
                print("初次连接成功")
                break
            time.sleep(1)
        else:
            print("初次连接失败，尝试重连...")
            self.retry_connection()

    def get_latest_frame(self):
        with self.lock:
            return self.buffer[-1] if len(self.buffer) > 0 else None


class Window6(QWidget):
    toWindow1_signal = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__()
        uic.loadUi('./ui/monitor.ui', self)
        self.resize(1920, 1080)
        self.move(0, 0)
        self.groupBox.move(150, 134)
        self.setWindowFlags(Qt.FramelessWindowHint)

        # self.horizontalLayout_1 = self.gridLayout_2.findChild(QHBoxLayout, "horizontalLayout_1")
        # self.horizontalLayout_2 = self.gridLayout_3.findChild(QHBoxLayout, "horizontalLayout_2")
        self.screen_label = QLabel(self)
        self.horizontalLayout.addWidget(self.screen_label)

        self.camera_label = QLabel(self)
        self.horizontalLayout_2.addWidget(self.camera_label)

        self.websocketClientScreen = WebSocketClient("screen")
        self.websocketClientCamera = WebSocketClient("camera")

        # self.websocketClientScreen.data_received.connect(self.show_screen)
        # self.websocketClientCamera.data_received.connect(self.show_camera)

        self.websocketClientCamera.start()
        self.websocketClientScreen.start()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.show_screen)
        self.timer.timeout.connect(self.show_camera)
        self.timer.start(30)  # 30ms尝试更新一次画面

        # 按钮事件绑定
        self.endBtn.clicked.connect(self.finishExperiment) #结束实验和范式？

    def show_screen(self):
        frame_data = self.websocketClientScreen.get_latest_frame()
        if frame_data:
            pixmap = QPixmap()
            pixmap.loadFromData(QByteArray(frame_data))

            # 调整图像大小
            target_width = 640  # 设置目标宽度
            target_height = 480  # 设置目标高度

            # 使用 scaled() 方法调整大小，保持比例 (保持宽高比)
            scaled_pixmap = pixmap.scaled(target_width, target_height,
                                          aspectRatioMode=Qt.KeepAspectRatio,
                                          transformMode=Qt.SmoothTransformation)

            self.screen_label.setPixmap(scaled_pixmap)


    def show_camera(self):
        frame_data = self.websocketClientCamera.get_latest_frame()
        if frame_data:
            pixmap = QPixmap()
            pixmap.loadFromData(QByteArray(frame_data))

            # 调整图像大小
            target_width = 640  # 设置目标宽度
            target_height = 480  # 设置目标高度

            # 使用 scaled() 方法调整大小，保持比例 (保持宽高比)
            scaled_pixmap = pixmap.scaled(target_width, target_height,
                                          aspectRatioMode=Qt.KeepAspectRatio,
                                          transformMode=Qt.SmoothTransformation)

            self.camera_label.setPixmap(scaled_pixmap)

    def finishExperiment(self):
        self.toWindow1_signal.emit()
