# ui/main_window.py
from datetime import datetime
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QTextEdit, QLineEdit, QPushButton, QProgressBar, QLabel, QGroupBox)
from PyQt6.QtCore import QTimer

# 从核心模块导入
from core.digital_life import DigitalLife
from core.tools import SECURITY_GATEWAY

# 从 AI 模块导入工作线程
from ai.workers import AIChatWorker, ReflectionWorker, WorldviewEvolutionWorker


class MainWindow(QMainWindow):
    def __init__(self, sprite: DigitalLife):
        super().__init__()
        self.sprite = sprite
        self.init_ui()
        self.sprite.set_logger(self.append_system_log)
        
        self.heartbeat_timer = QTimer(self)
        self.heartbeat_timer.timeout.connect(self.on_tick)
        self.heartbeat_timer.start(5000)
        
        self.update_status_bars()
        self.idle_seconds = 0
        self.wander_timer = QTimer(self)
        self.wander_timer.timeout.connect(self.check_curiosity)
        self.wander_timer.start(1000) 

    def init_ui(self):
        self.setWindowTitle(f"电子精灵 - {self.sprite.name}")
        self.resize(600, 700)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        status_group = QGroupBox("精灵状态")
        status_layout = QVBoxLayout()
        
        e_layout = QHBoxLayout()
        e_layout.addWidget(QLabel("🔋 精力:"))
        self.bar_energy = QProgressBar()
        self.bar_energy.setStyleSheet("QProgressBar::chunk { background-color: #4CAF50; }")
        e_layout.addWidget(self.bar_energy)
        status_layout.addLayout(e_layout)

        h_layout = QHBoxLayout()
        h_layout.addWidget(QLabel("🍔 饥饿:"))
        self.bar_hunger = QProgressBar()
        self.bar_hunger.setStyleSheet("QProgressBar::chunk { background-color: #FF9800; }")
        h_layout.addWidget(self.bar_hunger)
        status_layout.addLayout(h_layout)

        m_layout = QHBoxLayout()
        m_layout.addWidget(QLabel("💖 心情:"))
        self.bar_mood = QProgressBar()
        self.bar_mood.setStyleSheet("QProgressBar::chunk { background-color: #E91E63; }")
        m_layout.addWidget(self.bar_mood)
        status_layout.addLayout(m_layout)
        
        self.lbl_sleep_status = QLabel("当前状态: 清醒")
        self.lbl_sleep_status.setStyleSheet("font-weight: bold; color: #2196F3;")
        status_layout.addWidget(self.lbl_sleep_status)

        status_group.setLayout(status_layout)
        main_layout.addWidget(status_group)

        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setStyleSheet("background-color: #f5f5f5; font-size: 14px;")
        main_layout.addWidget(self.chat_history)

        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("和精灵说点什么吧... 输入 '反思' 触发进化")
        self.input_field.returnPressed.connect(self.send_message) 
        input_layout.addWidget(self.input_field)

        self.btn_send = QPushButton("发送 / 执行")
        self.btn_send.clicked.connect(self.send_message)
        self.btn_send.setStyleSheet("background-color: #2196F3; color: white; padding: 5px;")
        input_layout.addWidget(self.btn_send)

        main_layout.addLayout(input_layout)
        
        self.append_system_log(f"=== 灵魂注入完毕！现在你可以和 {self.sprite.name} 聊天了 ===")

    def update_status_bars(self):
        self.bar_energy.setValue(int(self.sprite.energy))
        self.bar_hunger.setValue(int(self.sprite.hunger))
        self.bar_mood.setValue(int(self.sprite.mood))
        
        status_text = "😴 睡着了" if self.sprite.is_sleeping else "😊 清醒"
        if self.sprite.is_system_forced_sleep:
            status_text += " (系统高负载强制休眠中)"
        self.lbl_sleep_status.setText(f"当前状态: {status_text}")

    def on_tick(self):
        self.sprite.tick()
        self.update_status_bars()
        if self.sprite.new_experience_count >= 10:
            self.trigger_worldview_evolution()

    def trigger_worldview_evolution(self):
        self.sprite.new_experience_count = 0 
        self.append_system_log(f"🌌 【灵魂沉淀】{self.sprite.name} 经历了许多事，她正在脑海中重新构建自己的世界观...")
        
        self.wv_worker = WorldviewEvolutionWorker(self.sprite)
        self.wv_worker.finished.connect(self.handle_worldview_finished)
        self.wv_worker.error.connect(lambda e: self.append_system_log(f"【灵魂沉淀失败】: {e}"))
        self.wv_worker.start()

    def handle_worldview_finished(self, new_worldview: str):
        self.sprite.save_worldview(new_worldview)
        self.append_system_log(f"<b style='color:#009688;'>🌌 【灵魂升华】{self.sprite.name} 形成了新的世界观：</b>")
        self.append_system_log(f"<i style='color:#009688;'>\"{new_worldview}\"</i>")

    def append_system_log(self, text: str):
        self.chat_history.append(f"<span style='color: gray;'>{text}</span>")

    def append_chat(self, sender: str, text: str, color: str = "black"):
        time_str = datetime.now().strftime("%H:%M:%S")
        self.chat_history.append(f"<b style='color:{color}'>[{time_str}] {sender}:</b> {text}")

    def send_message(self):
        user_text = self.input_field.text().strip()
        if not user_text: return
        self.idle_seconds = 0 

        self.input_field.clear()
        self.append_chat("你", user_text, "#1976D2")

        if user_text == "反思":
            self.trigger_reflection()
            return

        self.btn_send.setEnabled(False)
        self.input_field.setEnabled(False)
        self.append_system_log(f"[{self.sprite.name} 正在思考...]")

        self.worker = AIChatWorker(self.sprite, user_text)
        self.worker.finished.connect(lambda intent, ut=user_text: self.handle_ai_response(intent, ut))
        self.worker.error.connect(self.handle_ai_error)
        self.worker.start()

    def handle_ai_response(self, intent: dict, user_text: str):
        reply = intent.get('reply', '...')
        action = intent.get('action', 'none')
        params = intent.get('params', {})

        self.append_chat(self.sprite.name, reply, "#E64A19")

        if action == 'feed':
            self.sprite.feed()
        elif action == 'play':
            self.sprite.play()
        elif action == 'sleep' and not self.sprite.is_sleeping:
            self.sprite.is_sleeping = True
            self.append_system_log(f"【系统】{self.sprite.name} 闭上眼睛，进入了梦乡...")
        elif action == 'wake' and self.sprite.is_sleeping:
            self.sprite.is_sleeping = False
            self.append_system_log(f"【系统】{self.sprite.name} 揉了揉眼睛，醒过来了！")
        elif action in SECURITY_GATEWAY:
            if self.sprite.is_sleeping:
                self.append_system_log(f"【系统】嘘... {self.sprite.name} 正在深度休眠，无法执行系统操作。")
            else:
                try:
                    res_msg = SECURITY_GATEWAY[action](**params)
                    self.append_system_log(res_msg)
                    if action == 'search_web':
                        self.append_system_log(f"✨ [{self.sprite.name} 正在快速阅读网页情报，并组织语言...]")
                        observation_text = f"【系统观察结果】：\n{res_msg}\n请结合上述真实情报，用你自己的性格和语气直接回答主人的问题。不要机械地重复原文，要像聊天一样自然总结。输出的 JSON 中 action 必须设定为 'none'。"
                        
                        self.summary_worker = AIChatWorker(self.sprite, observation_text)
                        self.summary_worker.finished.connect(
                            lambda new_intent, ut=user_text: self.handle_ai_response(new_intent, ut)
                        )
                        self.summary_worker.error.connect(self.handle_ai_error)
                        self.summary_worker.start()
                        return
                except Exception as e:
                    self.append_system_log(f"【网关报错】操作失败: {e}")
        elif action != 'none':
            self.append_system_log(f"【系统】未知的动作指令: {action}")

        if user_text == "[内在好奇心]":
            self.sprite.record_log("（小电的思维漫游）", action, reply)
            self.sprite.add_context("（你在发呆思考）", intent)
            self.sprite.embed_into_memory(reply, "精灵")
        else:
            self.sprite.record_log(user_text, action, reply)
            self.sprite.add_context(user_text, intent) 
            self.sprite.embed_into_memory(user_text, "主人")
            self.sprite.embed_into_memory(reply, "精灵")
            
        self.update_status_bars()
        self.restore_input()

    def handle_ai_error(self, err_msg: str):
        self.append_system_log(f"❌ AI 大脑连接失败: {err_msg}")
        self.restore_input()

    def trigger_reflection(self):
        self.btn_send.setEnabled(False)
        self.input_field.setEnabled(False)
        self.append_system_log(f"✨ 【进化系统】{self.sprite.name} 闭上眼睛，开始进入深度反思状态...")
        
        self.reflect_worker = ReflectionWorker(self.sprite)
        self.reflect_worker.progress.connect(self.append_system_log)
        self.reflect_worker.finished.connect(self.handle_reflection_finished)
        self.reflect_worker.error.connect(self.handle_reflection_error)
        self.reflect_worker.start()

    def handle_reflection_finished(self, new_rules: list):
        self.sprite.save_preferences(new_rules) 
        self.append_system_log(f"<b style='color:#9C27B0;'>【进化系统】{self.sprite.name} 顿悟了！全新的性格设定：</b>")
        for i, rule in enumerate(new_rules):
            self.append_system_log(f"<span style='color:#9C27B0;'>  {i+1}. {rule}</span>")
            
        self.append_system_log("记忆已更新，旧日记已归档。")
        self.restore_input()

    def handle_reflection_error(self, err_msg: str):
        self.append_system_log(f"<b style='color:red;'>❌ 【进化系统】反思中断: {err_msg}</b>")
        self.restore_input()

    def check_curiosity(self):
        self.idle_seconds += 1
        if self.sprite.is_sleeping or not self.btn_send.isEnabled():
            return
        if self.idle_seconds == 100:
            self.trigger_mind_wandering()

    def trigger_mind_wandering(self):
        self.idle_seconds = 0 
        self.btn_send.setEnabled(False)
        self.input_field.setEnabled(False)
        self.append_system_log(f"✨ 【好奇心引擎】{self.sprite.name} 觉得有点无聊，大脑开始思维漫游...")
        
        internal_thought = """
                【内在潜意识】：你现在很无聊，并且对人类世界、宇宙或者哲学充满好奇。
                请环顾你脑海中的知识，提出一个你一直想不通的有趣问题（比如生活常识、科学冷知识）。
                你必须使用 'search_web' 工具去寻找答案。不用等主人吩咐，自己行动！
                
                输出格式严格遵守：
                {"reply": "我突然很好奇...", "action": "search_web", "params": {"query": "你真正想搜索的精准关键词"}}
                """
        self.worker = AIChatWorker(self.sprite, internal_thought)
        self.worker.finished.connect(lambda intent: self.handle_ai_response(intent, "[内在思维漫游]"))
        self.worker.error.connect(self.handle_ai_error)
        self.worker.start()

    def restore_input(self):
        self.btn_send.setEnabled(True)
        self.input_field.setEnabled(True)
        self.input_field.setFocus()

    def closeEvent(self, event):
        self.append_system_log("正在保存精灵记忆...")
        self.sprite.save_state()
        print("记忆保存完毕。世界关闭。")
        event.accept()