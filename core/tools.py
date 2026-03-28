# core/tools.py
import os
import webbrowser
from datetime import datetime
from duckduckgo_search import DDGS

def tool_write_memo(content: str) -> str:
    memo_dir = "memos"
    if not os.path.exists(memo_dir):
        os.makedirs(memo_dir)
    filename = f"{memo_dir}/memo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    return f"【系统执行】成功在本地创建了备忘录：{filename}"

def tool_open_website(url: str) -> str:
    allowed_domains = ["weather.com", "bilibili.com", "music.163.com", "baidu.com"]
    if any(domain in url for domain in allowed_domains):
        webbrowser.open(url)
        return f"【系统执行】正在为你打开网页：{url}"
    else:
        return f"【安全网关拦截】精灵试图打开未授权的网址：{url}。操作已拒绝！"

def tool_search_web(query: str) -> str:
    """安全技能 3：互联网搜索（小电的眼睛）"""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
            
        if not results:
            return f"【系统执行】搜索 '{query}' 没有找到相关结果。可能是太生僻了。"
            
        res_text = f"【系统执行】小电通过网络搜索 '{query}' 获得了以下情报：\n"
        for i, r in enumerate(results):
            title = r.get('title', '未知标题')
            body = r.get('body', '无摘要')
            res_text += f"{i+1}. {title}: {body}\n"
            
        return res_text
    except Exception as e:
        return f"【网关报错】小电尝试上网时遇到了网络波动: {e}"
    
SECURITY_GATEWAY = {
    "write_memo": tool_write_memo,
    "open_website": tool_open_website,
    "search_web": tool_search_web
}