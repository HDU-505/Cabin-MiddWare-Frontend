# -*- coding: utf-8 -*-

import threading
import time
import websocket
from PyQt5.QtCore import QThread, pyqtSignal


class ExperimentWebSocketClient(QThread):
    data_received = pyqtSignal(str)

    def __init__(self):
        super(ExperimentWebSocketClient, self).__init__()
        self.lock = threading.Lock()
        self.url = "ws://10.1.125.156:8888/websocket/experimentStatusServer?username=touchscreen"
        self.ws = None
        self.is_connected = False

    def on_message(self, ws, message):
        # print(message)
        # 返回试验状态到主进程
        self.data_received.emit(message)

    def on_error(self, ws, error):
        print("WebSocket error:", error)
        self.is_connected = False

    def on_close(self, ws, close_status_code, close_msg):
        print(f"WebSocket closed with code: {close_status_code}, message: {close_msg}")
        self.is_connected = False
        print("3s 后尝试重连...")
        time.sleep(3)
        self.retry_connection()

    def on_open(self, ws):
        print("WebSocket connection opened")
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