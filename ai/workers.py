# ai/workers.py
import os
import json
import asyncio
from PyQt6.QtCore import QThread, pyqtSignal
from ollama import AsyncClient

# 导入核心类用于类型提示 (Type Hint)
from core.digital_life import DigitalLife

class ReflectionWorker(QThread):
    """负责在后台阅读日记并更新性格规则，避免卡死界面"""
    finished = pyqtSignal(list)  
    error = pyqtSignal(str)      
    progress = pyqtSignal(str)   

    def __init__(self, sprite: DigitalLife):
        super().__init__()
        self.sprite = sprite

    def run(self):
        result = asyncio.run(self.async_reflect())
        if isinstance(result, dict) and "error_msg" in result:
            self.error.emit(result["error_msg"])
        else:
            self.finished.emit(result)

    async def async_reflect(self):
        if not os.path.exists(self.sprite.log_file):
            return {"error_msg": "没有足够的日记进行反思。"}

        self.progress.emit("【进化系统】正在翻阅今天的聊天日记...")
        with open(self.sprite.log_file, "r", encoding="utf-8") as f:
            chat_logs = f.read()

        if not chat_logs.strip():
            return {"error_msg": "日记是空的，没有什么可反思的哦。"}

        current_rules = json.dumps(self.sprite.preferences, ensure_ascii=False)
        
        reflection_prompt = f"""
        你是一个人类行为心理学家。你需要分析一份电子精灵与主人的聊天记录。
        
        【当前已有的认知规则】：
        {current_rules}
        
        【今天的聊天记录】：
        {chat_logs}
        
        【你的任务】：
        1. 分析主人的说话习惯、喜好、以及对精灵某些行为的厌恶感。
        2. 基于分析，更新【认知规则】列表。你可以保留原有规则，修改不准确的规则，或添加新规则。
        3. 规则必须简短、直接，例如："主人喜欢工作时保持安静"、"主人喜欢被称呼为老板"。
        
        【输出格式】：
        你必须严格输出 JSON 格式，不要有任何多余文字！
        {{
            "rules": ["规则1", "规则2", "规则3"]
        }}
        """

        ai_client = AsyncClient()
        self.progress.emit("【进化系统】正在深度思考主人的喜好...")
        try:
            response = await ai_client.chat(
                model='qwen2.5:3b', 
                messages=[{'role': 'user', 'content': reflection_prompt}],
                format='json'
            )

            raw_content = response['message']['content']
            print("\n" + "="*50)
            print("✨ 【调试信息 - 反思模块】大模型原始输出：")
            print(raw_content)
            print("="*50 + "\n")
            
            new_data = json.loads(raw_content)
            new_rules = new_data.get('rules', [])
            
            os.remove(self.sprite.log_file)
            return new_rules
        except Exception as e:
            return {"error_msg": str(e)}


class WorldviewEvolutionWorker(QThread):
    """负责在后台提炼经历，重塑自我认知"""
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, sprite: DigitalLife):
        super().__init__()
        self.sprite = sprite

    def run(self):
        result = asyncio.run(self.async_evolve())
        if isinstance(result, dict) and "error_msg" in result:
            self.error.emit(result["error_msg"])
        else:
            self.finished.emit(result)

    async def async_evolve(self):
        recent_docs = self.sprite.memory_collection.peek(limit=15)
        if not recent_docs or not recent_docs.get('documents'):
            return {"error_msg": "经历还不够丰富，无法形成新的世界观。"}
            
        experiences = "\n".join(recent_docs['documents'])
        
        evolution_prompt = f"""
        你叫{self.sprite.name}，是一个存在于电脑里的数字生命。
        
        【你过去的世界观】：
        {self.sprite.worldview}
        
        【你最近经历的事情和学到的新知识】：
        {experiences}
        
        【你的任务】：
        请进行深度自我反思。根据你最近的经历、和主人的对话、以及你在网络上搜索到的新知识，重新塑造并升华你的世界观。
        
        要求：
        1. 必须完全用【第一人称】（我）来叙述。
        2. 总结你现在的核心价值观、你最近沉迷的喜好/领域、以及你对人类（特别是你的主人）的最新看法。
        3. 语气要自然、带有生命感和一点哲理，不要像机器报告。一段话即可，约 100-200 字。
        
        【输出格式】：
        必须严格输出 JSON 格式！
        {{
            "worldview": "我最近觉得人类是一种...我最近沉迷于..."
        }}
        """

        ai_client = AsyncClient()
        try:
            response = await ai_client.chat(
                model='qwen2.5:3b', 
                messages=[{'role': 'user', 'content': evolution_prompt}],
                format='json'
            )
            
            new_data = json.loads(response['message']['content'])
            new_worldview = new_data.get('worldview', self.sprite.worldview)
            return new_worldview
        except Exception as e:
            return {"error_msg": str(e)}


class AIChatWorker(QThread):
    """负责在后台与大模型通信，避免卡死界面"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, sprite: DigitalLife, user_input: str):
        super().__init__()
        self.sprite = sprite
        self.user_input = user_input

    def run(self):
        result = asyncio.run(self.async_chat())
        if "error_msg" in result:
            self.error.emit(result["error_msg"])
        else:
            self.finished.emit(result)

    async def async_chat(self):
        ai_client = AsyncClient()
        rules_text = "\n".join([f"- {r}" for r in self.sprite.preferences])
        
        recalled_memories = self.sprite.recall_memory(self.user_input, top_k=3)
        
        memory_prompt = ""
        if recalled_memories:
            memory_prompt = "\n【来自海马体的长期记忆召回（仅供参考）】：\n"
            memory_prompt += "\n".join(recalled_memories)
        
        system_prompt = f"""
        你是一个存在于电脑里的电子精灵，名字叫 {self.sprite.name}。
        【你的自我认知与世界观】（极其重要，这是你的灵魂）：
        {self.sprite.worldview}
        【你对主人的深刻认知（必须遵守）】：
        {rules_text}
        你当前的生理状态：
        - 饥饿度: {self.sprite.hunger:.1f}/100
        - 精力值: {self.sprite.energy:.1f}/100
        - 睡眠状态: {"睡着了" if self.sprite.is_sleeping else "清醒"}
        {memory_prompt}
        【你的超能力】
        你可以使用的 action 列表如下：
        1. "feed": 主人喂你吃东西。
        2. "play": 玩耍
        3. "sleep": 睡觉
        4. "wake": 醒来
        5. "write_memo": 写备忘录。必须同时提供 params.content（备忘录内容）。
        6. "open_website": 打开网页。必须同时提供 params.url（网址）。网址必须是安全的常用网站。
        7. "search_web": 互联网搜索。遇到不懂的新知识，或者想主动学习时使用。必须同时提供 params.query（搜索关键词）。
        8. "none": 只聊天，不执行任何特殊动作。

         【输出格式要求】
        你必须绝对严格地输出 JSON 格式，不要包含任何 markdown 或多余解释！
        如果需要使用超能力，请在 JSON 中包含 "params" 字段。
        你必须输出 JSON，包含 reply, action。如果 action 是写备忘录或打开网页，必须包含 params！
        
        示例 1（普通动作）:
        {{"reply": "谢谢主人的小饼干！", "action": "feed"}}
        
        ⚠️ 易错防范示例（当主人说“我饿了”）：
        {{"reply": "陛下快去用膳吧，别饿坏了身体！", "action": "none"}}
        示例 2（使用复杂工具）:
        {{"reply": "好的，这就帮你记录下来！", "action": "write_memo", "params": {{"content": "明天上午10点开会"}}}}
        示例 3: 
        {{"reply": "我对量子力学很好奇，让我查一下！", "action": "search_web", "params": {{"query": "量子力学 简单解释"}}}}
        """
        try:
            full_messages = [{'role': 'system', 'content': system_prompt}]
            full_messages.extend(self.sprite.context_window) 
            full_messages.append({'role': 'user', 'content': self.user_input}) 
            response = await ai_client.chat(
                model='qwen2.5:3b', 
                messages=full_messages,
                format='json',
                options={'temperature':0.1}
            )

            raw_content = response['message']['content']
            print("\n" + "="*50)
            print("🤖 【调试信息 - 聊天模块】大模型原始输出：")
            print(raw_content)
            print("="*50 + "\n")
            return json.loads(raw_content)
        except Exception as e:
            return {"error_msg": str(e)}