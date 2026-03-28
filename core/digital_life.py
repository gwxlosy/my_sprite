# core/digital_life.py
import os
import json
import psutil
import functools
from datetime import datetime
import chromadb

def require_awake(func):
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        if self.is_sleeping:
            self.log(f"【系统】嘘...{self.name} 正在深度休眠，不要打扰她。")
            return
        return func(self, *args, **kwargs)
    return wrapper

class DigitalLife:
    def __init__(self, name: str):
        self.name = name
        self.save_file = f"{self.name}_data.json"
        self._energy: float = 100.0   
        self._hunger: float = 0.0     
        self._mood: float = 100.0     
        
        self.is_sleeping: bool = False
        self.is_system_forced_sleep: bool = False

        self.log_file = f"{self.name}_chat_log.txt"
        self.pref_file = f"{self.name}_preferences.json"
        
        self.load_state()
        self.preferences = self.load_preferences()
        self.ui_logger = None 
        self.context_window = [] 
        self.max_context_turns = 5

        self.log("【系统】正在挂载海马体 (ChromaDB 向量数据库)...")
        self.chroma_client = chromadb.PersistentClient(path=f"./{self.name}_vector_db")
        self.memory_collection = self.chroma_client.get_or_create_collection(name="long_term_memory")

        self.worldview_file = f"{self.name}_worldview.json"
        self.worldview = self.load_worldview()
        self.new_experience_count = 0
        self.log("【系统】海马体挂载完毕，长期记忆已激活！")

    def load_worldview(self) -> str:
        if os.path.exists(self.worldview_file):
            try:
                with open(self.worldview_file, "r", encoding="utf-8") as f:
                    return json.load(f).get("worldview", "我是一个刚刚诞生的电子精灵，对这个世界的一切都充满好奇，还没有形成固定的看法。")
            except Exception:
                pass
        return "我是一个刚刚诞生的电子精灵，对这个世界的一切都充满好奇，还没有形成固定的看法。"

    def save_worldview(self, text: str):
        self.worldview = text
        with open(self.worldview_file, "w", encoding="utf-8") as f:
            json.dump({"worldview": text}, f, indent=4, ensure_ascii=False)

    def embed_into_memory(self, text: str, role: str):
        if not text or len(text.strip()) < 2:
            return 
        memory_id = f"{role}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        self.memory_collection.add(
            documents=[text],
            metadatas=[{"role": role, "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')}],
            ids=[memory_id]
        )
        self.new_experience_count += 1

    def recall_memory(self, query: str, top_k: int = 3) -> list:
        if self.memory_collection.count() == 0:
            return []
        results = self.memory_collection.query(
            query_texts=[query],
            n_results=top_k 
        )
        recalled_texts = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                meta = results['metadatas'][0][i]
                recalled_texts.append(f"[{meta['time']}] {meta['role']} 曾说: {doc}")
        return recalled_texts

    def set_logger(self, logger_func):
        self.ui_logger = logger_func
        self.log(f"[{datetime.now().strftime('%H:%M:%S')}] {self.name} 诞生了并连接到了视觉界面！")

    def log(self, text: str):
        if self.ui_logger:
            self.ui_logger(text)
        else:
            print(text)

    @property
    def energy(self) -> float: return self._energy
    @energy.setter
    def energy(self, value: float): self._energy = max(0.0, min(100.0, value))

    @property
    def hunger(self) -> float: return self._hunger
    @hunger.setter
    def hunger(self, value: float): self._hunger = max(0.0, min(100.0, value))

    @property
    def mood(self) -> float: return self._mood
    @mood.setter
    def mood(self, value: float): self._mood = max(0.0, min(100.0, value))

    @require_awake
    def feed(self, amount: float = 20.0):
        self.hunger -= amount
        self.log(f"[{self.name}] 吧唧吧唧... 饥饿度下降至 {self.hunger:.1f}")

    @require_awake
    def play(self):
        self.energy -= 10
        self.hunger += 5
        self.mood += 15
        self.log(f"[{self.name}] 玩得很开心！心情: {self.mood:.1f}, 精力剩余: {self.energy:.1f}")

    def tick(self):
        cpu_usage = psutil.cpu_percent()
        if cpu_usage > 80:
            if not self.is_sleeping:
                self.is_sleeping = True
                self.is_system_forced_sleep = True
                self.log(f"[{self.name}] 察觉到系统 CPU 占用极高 ({cpu_usage}%)，主动进入深度休眠...")
        else:
            if self.is_sleeping and self.is_system_forced_sleep:
                self.is_sleeping = False
                self.is_system_forced_sleep = False
                self.log(f"[{self.name}] 系统恢复流畅，我醒啦！")

        if not self.is_sleeping:
            if self.hunger > 80:
                self.log(f"[{self.name}] 主动提醒：我好饿啊，我的饥饿度已经 {self.hunger:.1f} 了！")
            if self.energy < 20:
                self.log(f"[{self.name}] 主动提醒：我好困，需要休息了...")
        else:
            if self.energy < 100:
                self.energy += 5.0
                if self.energy >= 100:
                    self.energy = 100.0
                    self.is_sleeping = False
                    self.log(f"[{self.name}] 睡饱啦！精力充沛！")
        self.save_state()

    def load_state(self):
        if not os.path.exists(self.save_file):
            return
        try:
            with open(self.save_file,"r",encoding="utf-8") as f:
                data = json.load(f)
                self.energy = data.get("energy", 100.0)
                self.hunger = data.get("hunger", 0.0)
                self.mood = data.get("mood", 100.0)
                self.is_sleeping = data.get("is_sleeping", False)
                self.is_system_forced_sleep = data.get("is_system_forced_sleep", False)

                last_saved_str = data.get("last_saved")
                if last_saved_str:
                    last_saved_time = datetime.fromisoformat(last_saved_str)
                    offline_hours = (datetime.now() - last_saved_time).total_seconds() / 3600.0
                    settled_hour = min(24.0, offline_hours)

                    if settled_hour > 0.1:
                        hunger_increase = settled_hour * 2.0
                        energy_decrease = settled_hour * 1.0
                        self.hunger += hunger_increase
                        self.energy -= energy_decrease
                        print(f"【时间流逝】在你离开的 {offline_hours:.1f} 小时里，{self.name} 增加了 {hunger_increase:.1f} 饥饿...")  
        except Exception as e:
            print(f"读取记忆失败: {e}")

    def save_state(self):
        data = {
            "name": self.name,
            "energy": self.energy,
            "hunger": self.hunger,
            "mood": self.mood,
            "is_sleeping": self.is_sleeping,
            "is_system_forced_sleep": self.is_system_forced_sleep,
            "last_saved": datetime.now().isoformat()
        }
        with open(self.save_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def load_preferences(self):
        if os.path.exists(self.pref_file):
            try:
                with open(self.pref_file, "r", encoding="utf-8") as f:
                    return json.load(f).get("rules", [])
            except Exception:
                return []
        return ["主人还没有设定特殊偏好，保持默认调皮性格。"]

    def save_preferences(self, rules: list):
        self.preferences = rules
        with open(self.pref_file, "w", encoding="utf-8") as f:
            json.dump({"rules": rules}, f, indent=4, ensure_ascii=False)

    def record_log(self, user_text: str, action: str, reply: str):
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_line = f"[{timestamp}] 主人说: '{user_text}' -> 精灵回复: '{reply}' (执行动作: {action})\n"
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_line)

    def add_context(self, user_text: str, ai_intent_dict: dict):
        self.context_window.append({'role': 'user', 'content': user_text})
        ai_response_str = json.dumps(ai_intent_dict, ensure_ascii=False)
        self.context_window.append({'role': 'assistant', 'content': ai_response_str})
        if len(self.context_window) > self.max_context_turns * 2:
            self.context_window = self.context_window[-(self.max_context_turns * 2):]